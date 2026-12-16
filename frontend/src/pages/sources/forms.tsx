// Settings › Sources: the forms of a mailbox (IMAP) and of a folder source (scanner share, WebDAV, Microsoft 365).
import { useState } from 'react'
import { api, separatorUrl, type Mailbox, type Source } from '../../api'
import { ApiError } from '../../lib/http'
import { useBusy } from '../../lib/hooks'
import { getLang, t } from '../../i18n'
import { DEFAULT_PORT } from './shared'
import { differs, useUnsaved } from '../../lib/unsaved'

/** Changing the address or the user of a source needs the password again (so it never goes to a new server unasked). */
const pwRequired = (e: unknown) => e instanceof ApiError && e.code === 'password_required'

const emptyBox = { name: '', host: '', port: '', security: 'ssl', username: '', password: '', folder: 'INBOX', only_keyword: '', interval_min: 15, read_only: true, sync_tags: true, store_mail: false, mark_filed: true, filed_keyword: 'DocsFiled', enabled: false, tags: '' }
const emptySrc = { name: '', kind: 'folder', path: '/consume', username: '', password: '', recursive: true, subfolder_tags: true, tags: '', after: 'move', interval_min: 5, enabled: false, shared_inbox: false, separator_sheets: false, drop_blank_pages: false, client_id: '', tenant: '' }
export type M365Defaults = { client_id: string; tenant: string; cloud: string }
export const PATH_OF: Record<string, string> = { folder: '/consume', webdav: 'https://cloud.example.org/remote.php/dav/files/me/Scans/', m365: '' }

/** "a, b, c" → ["a", "b", "c"] (the mailbox's own tags) */
const splitTags = (v: unknown) => String(v ?? '').split(',').map(s => s.trim()).filter(Boolean)

export function BoxForm({ init, onSaved, onCancel }: { init?: Mailbox; onSaved: () => void; onCancel: () => void }) {
  const [b, setB] = useState<Record<string, unknown>>(init ? { ...init, password: '', only_keyword: init.only_keyword ?? '', port: init.port ?? '', security: init.security || 'ssl', tags: (init.tags ?? []).join(', ') } : { ...emptyBox })
  const [start] = useState(b)
  useUnsaved(differs(b, start))
  const [busy, run] = useBusy()
  const [needPw, setNeedPw] = useState(false)
  const security = String(b.security || 'ssl')
  const f = (k: string, label: string, type = 'text', hint?: string) => (
    <label className="f">{label}<input className="field" type={type} value={String(b[k] ?? '')} placeholder={hint} onChange={e => setB({ ...b, [k]: type === 'number' ? Number(e.target.value) : e.target.value })} /></label>
  )
  const c = (k: string, label: string) => <label className="check"><input type="checkbox" checked={!!b[k]} onChange={e => setB({ ...b, [k]: e.target.checked })} />{label}</label>
  return (
    <form className="card col" onSubmit={e => {
      e.preventDefault()
      run(async () => {
        try { await api.saveMailbox({ ...b, port: b.port ? Number(b.port) : null, security, password: b.password || null, only_keyword: b.only_keyword || null, tags: splitTags(b.tags) }) } catch (x) { if (pwRequired(x)) { setNeedPw(true); throw new Error(t('passwordRequired')) } throw x }
        onSaved()
      }, t('saved'))
    }}>
      <div className="kv">
        {f('name', t('name'))}{f('host', t('host'), 'text', t('hostExample'))}
        <label className="f">{t('security')}<select className="field" value={security} onChange={e => setB({ ...b, security: e.target.value })}>
          <option value="ssl">{t('secSsl')}</option><option value="starttls">{t('secStarttls')}</option><option value="none">{t('secNone')}</option>
        </select></label>
        <label className="f">{t('port')}<input className="field" type="number" min={1} max={65535} value={String(b.port ?? '')} placeholder={String(DEFAULT_PORT[security])} onChange={e => setB({ ...b, port: e.target.value })} /></label>
        {f('username', t('user'))}{f('password', t('password'), 'password', init ? t('passwordKeep') : '')}
        {f('folder', t('folder'), 'text', t('folderExample'))}{f('only_keyword', t('onlyKeyword'), 'text', 'Docs')}
        {f('interval_min', t('interval'), 'number')}{f('filed_keyword', t('filedKeyword'))}
        {f('tags', t('tags'), 'text', t('mailboxTagsExample'))}
      </div>
      <div className="small muted">{t('mailboxTagsHint')}</div>
      <div className="small muted">{t('folderHint')}</div>
      {security === 'none' && <div className="small warnbox">{t('secNoneHint')}</div>}
      {needPw && !b.password && <div className="small warn" role="alert">{t('passwordRequired')}</div>}
      <div className="row">{c('read_only', t('readOnly'))}{c('mark_filed', t('markFiled'))}{c('sync_tags', t('syncTags'))}{c('store_mail', t('storeMail'))}{c('enabled', t('enabled'))}</div>
      <div className="row"><button className="btn primary" disabled={busy}>{t('save')}</button><button type="button" className="btn ghost" onClick={onCancel}>{t('cancel')}</button></div>
    </form>
  )
}

export function SourceForm({ init, defaults, onSaved, onCancel }: { init?: Source; defaults?: M365Defaults; onSaved: () => void; onCancel: () => void }) {
  const [x, setX] = useState<Record<string, unknown>>(init ? { ...init, password: '', tags: init.tags.join(', '), client_id: init.m365?.client_id ?? '', tenant: init.m365?.tenant ?? '' }
    : { ...emptySrc, client_id: defaults?.client_id ?? '', tenant: defaults?.tenant ?? 'common' })
  const m365 = x.kind === 'm365'
  const [start] = useState(x)
  useUnsaved(differs(x, start))
  const [busy, run] = useBusy()
  const [needPw, setNeedPw] = useState(false)
  const f = (k: string, label: string, type = 'text', hint?: string) => (
    <label className="f">{label}<input className="field" type={type} value={String(x[k] ?? '')} placeholder={hint} onChange={e => setX({ ...x, [k]: type === 'number' ? Number(e.target.value) : e.target.value })} /></label>
  )
  const c = (k: string, label: string) => <label className="check"><input type="checkbox" checked={!!x[k]} onChange={e => setX({ ...x, [k]: e.target.checked })} />{label}</label>
  return (
    <form className="card col" onSubmit={e => {
      e.preventDefault()
      run(async () => {
        const body = { ...x }
        delete body.m365
        try { await api.saveSource({ ...body, password: x.password || null, tags: String(x.tags ?? '').split(',').map(s => s.trim()).filter(Boolean), client_id: m365 ? x.client_id : null, tenant: m365 ? x.tenant : null }) } catch (e) { if (pwRequired(e)) { setNeedPw(true); throw new Error(t('passwordRequired')) } throw e }
        onSaved()
      }, t('saved'))
    }}>
      <div className="kv">
        {f('name', t('name'))}
        <label className="f">{t('kind')}<select className="field" value={String(x.kind)} disabled={!!init} onChange={e => setX({ ...x, kind: e.target.value, path: PATH_OF[e.target.value] ?? '' })}>
          <option value="folder">{t('kindFolder')}</option><option value="webdav">{t('kindWebdav')}</option><option value="m365">{t('m365KindLong')}</option>
        </select></label>
        {!m365 && f('path', x.kind === 'webdav' ? t('url') : t('path'))}
        {m365 && f('client_id', t('m365ClientId'), 'text', '00000000-0000-0000-0000-000000000000')}
        {m365 && f('tenant', t('m365Tenant'), 'text', 'common')}
        {f('tags', t('tags'), 'text', t('sourceTagsExample'))}
        {x.kind === 'webdav' && f('username', t('user'))}
        {x.kind === 'webdav' && f('password', t('password'), 'password', init ? t('passwordKeep') : '')}
        <label className="f">{t('afterImport')}<select className="field" value={String(x.after)} onChange={e => setX({ ...x, after: e.target.value })}>
          <option value="move">{t('afterMove')}</option><option value="delete">{t('afterDelete')}</option><option value="keep">{t('afterKeep')}</option>
        </select></label>
        {f('interval_min', t('interval'), 'number')}
      </div>
      {needPw && !x.password && <div className="small warn" role="alert">{t('passwordRequired')}</div>}
      {m365 && <div className="small muted">{t('m365FormHint')}</div>}
      <div className="row">{c('recursive', t('recursive'))}{c('subfolder_tags', t('subfolderTags'))}{c('shared_inbox', t('grpSourceShared'))}{c('separator_sheets', t('sepSource'))}{c('drop_blank_pages', t('blankSource'))}{c('enabled', t('enabled'))}</div>
      {!!x.shared_inbox && <div className="small muted">{t('grpSourceSharedHint')}</div>}
      {!!x.drop_blank_pages && <div className="small muted">{t('blankSourceHint')}</div>}
      {!!x.separator_sheets && <div className="small muted">{t('sepSourceHint')} <a href={separatorUrl(getLang())} target="_blank" rel="noreferrer">{t('sepPrint')}</a></div>}
      <div className="row"><button className="btn primary" disabled={busy}>{t('save')}</button><button type="button" className="btn ghost" onClick={onCancel}>{t('cancel')}</button></div>
    </form>
  )
}

