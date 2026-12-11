// Where documents come from: mailboxes (IMAP, standalone only) and folders (scanner share, WebDAV cloud folder).
// Mailboxes take a port and the encryption (SSL/TLS, STARTTLS or none); the port follows the encryption unless set.
import { useState } from 'react'
import { api, type Mailbox, type Source } from '../api'
import { ErrorBox, Load } from '../components/Load'
import { changed } from '../lib/events'
import { fmtDate } from '../lib/docs'
import { ApiError, http } from '../lib/http'
import { useBusy, useLoad } from '../lib/hooks'
import { useMe } from '../lib/session'
import { afterUndo, toast } from '../lib/toast'
import { t } from '../i18n'
import { differs, useUnsaved } from '../lib/unsaved'

/** Changing the address or the user of a source needs the password again (so it never goes to a new server unasked). */
const pwRequired = (e: unknown) => e instanceof ApiError && e.code === 'password_required'

const DEFAULT_PORT: Record<string, number> = { ssl: 993, starttls: 143, none: 143 }
const emptyBox = { name: '', host: '', port: '', security: 'ssl', username: '', password: '', folder: 'INBOX', only_keyword: '', interval_min: 15, read_only: true, sync_tags: true, store_mail: true, mark_filed: true, filed_keyword: 'DocsFiled', enabled: false }
const emptySrc = { name: '', kind: 'folder', path: '/consume', username: '', password: '', recursive: true, subfolder_tags: true, tags: '', after: 'move', interval_min: 5, enabled: false }

function BoxForm({ init, onSaved, onCancel }: { init?: Mailbox; onSaved: () => void; onCancel: () => void }) {
  const [b, setB] = useState<Record<string, unknown>>(init ? { ...init, password: '', only_keyword: init.only_keyword ?? '', port: init.port ?? '', security: init.security || 'ssl' } : { ...emptyBox })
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
        try { await api.saveMailbox({ ...b, port: b.port ? Number(b.port) : null, security, password: b.password || null, only_keyword: b.only_keyword || null }) } catch (x) { if (pwRequired(x)) { setNeedPw(true); throw new Error(t('passwordRequired')) } throw x }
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
      </div>
      <div className="small muted">{t('folderHint')}</div>
      {security === 'none' && <div className="small warnbox">{t('secNoneHint')}</div>}
      {needPw && !b.password && <div className="small warn" role="alert">{t('passwordRequired')}</div>}
      <div className="row">{c('read_only', t('readOnly'))}{c('mark_filed', t('markFiled'))}{c('sync_tags', t('syncTags'))}{c('store_mail', t('storeMail'))}{c('enabled', t('enabled'))}</div>
      <div className="row"><button className="btn primary" disabled={busy}>{t('save')}</button><button type="button" className="btn ghost" onClick={onCancel}>{t('cancel')}</button></div>
    </form>
  )
}

function SourceForm({ init, onSaved, onCancel }: { init?: Source; onSaved: () => void; onCancel: () => void }) {
  const [x, setX] = useState<Record<string, unknown>>(init ? { ...init, password: '', tags: init.tags.join(', ') } : { ...emptySrc })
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
        try { await api.saveSource({ ...x, password: x.password || null, tags: String(x.tags ?? '').split(',').map(s => s.trim()).filter(Boolean) }) } catch (e) { if (pwRequired(e)) { setNeedPw(true); throw new Error(t('passwordRequired')) } throw e }
        onSaved()
      }, t('saved'))
    }}>
      <div className="kv">
        {f('name', t('name'))}
        <label className="f">{t('kind')}<select className="field" value={String(x.kind)} onChange={e => setX({ ...x, kind: e.target.value, path: e.target.value === 'webdav' ? 'https://cloud.example.org/remote.php/dav/files/me/Scans/' : '/consume' })}>
          <option value="folder">{t('kindFolder')}</option><option value="webdav">{t('kindWebdav')}</option><option value="m365" disabled>{t('kindM365')} ({t('planned')})</option>
        </select></label>
        {f('path', x.kind === 'webdav' ? t('url') : t('path'))}
        {f('tags', t('tags'), 'text', t('sourceTagsExample'))}
        {x.kind === 'webdav' && f('username', t('user'))}
        {x.kind === 'webdav' && f('password', t('password'), 'password', init ? t('passwordKeep') : '')}
        <label className="f">{t('afterImport')}<select className="field" value={String(x.after)} onChange={e => setX({ ...x, after: e.target.value })}>
          <option value="move">{t('afterMove')}</option><option value="delete">{t('afterDelete')}</option><option value="keep">{t('afterKeep')}</option>
        </select></label>
        {f('interval_min', t('interval'), 'number')}
      </div>
      {needPw && !x.password && <div className="small warn" role="alert">{t('passwordRequired')}</div>}
      <div className="row">{c('recursive', t('recursive'))}{c('subfolder_tags', t('subfolderTags'))}{c('enabled', t('enabled'))}</div>
      <div className="row"><button className="btn primary" disabled={busy}>{t('save')}</button><button type="button" className="btn ghost" onClick={onCancel}>{t('cancel')}</button></div>
    </form>
  )
}

type Inbox = { domain: string; senders: Record<string, string[]>; require_sender: boolean }
type Tried = { user: string | null; space?: string | null; tags: string[]; unknown: string[]; corrected: Record<string, string> }

function MailIn() {
  const [cfg, setCfg] = useState<Inbox | null>(null)
  const [senders, setSenders] = useState('')
  const state = useLoad(async () => {
    const [l, c, m] = await Promise.all([http.get<{ link?: string | null; code: string; mail_domain: string }>('/intake-link'), http.get<Inbox>('/inbox'), http.get<{ id: string; login: string }>('/me')])
    setCfg(c); setSenders((c.senders[m.id] ?? []).join(', '))
    return { link: l, me: m }
  }, [])
  const [addr, setAddr] = useState('')
  const [tried, setTried] = useState<Tried | null>(null)
  const [busy, run] = useBusy()
  if (state.error) return <ErrorBox error={state.error} onRetry={state.reload} />
  if (!state.data || !cfg) return null
  const { link, me } = state.data
  const save = () => run(async () => { await http.post('/inbox', { ...cfg, senders: { ...cfg.senders, [me.id]: senders.split(/[,\s]+/).filter(Boolean) } }); state.reload() }, t('saved'))
  const example = `versicherung+auto+${me.login}@${cfg.domain || 'docs.example.com'}`
  return (
    <div className="col">
      <h2>{t('mailInTitle')}</h2>
      <div className="small muted">{t('mailInHint')}</div>
      <div className="card col" style={{ gap: 8 }}>
        <b>{t('intakeLink')}</b>
        {link.link ? (
          <div className="row"><input className="field grow mono" readOnly value={link.link} onFocus={e => e.target.select()} aria-label={t('intakeLink')} />
            <button className="btn sm" onClick={async () => { try { await navigator.clipboard.writeText(link.link!); toast(t('copied')) } catch { /* select instead */ } }}>{t('copy')}</button>
            <button className="btn sm ghost" onClick={() => afterUndo(t('intakeRotateToast'), 'intake-link', async () => { await http.post('/intake-link'); state.reload() })}>{t('intakeRotate')}</button></div>
        ) : <div className="small muted">{t('intakeNoUrl')}</div>}
      </div>
      <div className="card col" style={{ gap: 8 }}>
        <b>{t('mailInAddress')}</b>
        <div className="row">
          <label className="f">{t('mailInDomain')}<input className="field" style={{ width: 240 }} value={cfg.domain} placeholder="docs.example.com" onChange={e => setCfg({ ...cfg, domain: e.target.value })} /></label>
          <label className="f grow">{t('mailInSenders')}<input className="field" value={senders} placeholder={t('sendersExample')} onChange={e => setSenders(e.target.value)} /></label>
          <button className="btn primary" disabled={busy} onClick={save}>{t('save')}</button>
        </div>
        <div className="small muted">{t('mailInExample')} <code className="break">{example}</code></div>
        <form className="row" onSubmit={e => { e.preventDefault(); run(async () => setTried(await http.post<Tried>('/inbox/try', { address: addr || example }))) }}>
          <input className="field grow mono" value={addr} placeholder={example} onChange={e => setAddr(e.target.value)} aria-label={t('mailInTry')} />
          <button className="btn sm">{t('mailInTry')}</button>
        </form>
        {tried && <div className="row small" style={{ gap: 6 }}>
          <span className={tried.user ? '' : 'warn-text'}>→ {tried.user ?? t('mailNoPerson')}{tried.space ? ` · ${tried.space}` : ''}</span>
          {tried.tags.map(x => <span key={x} className="chip small">{x}</span>)}
          {Object.entries(tried.corrected).map(([a, b]) => <span key={a} className="muted">{a} → {b}</span>)}
          {tried.unknown.map(x => <span key={x} className="chip small warn">{x}? ({t('mailInSuggested')})</span>)}
        </div>}
      </div>
    </div>
  )
}

/** Administrators name the hosts, addresses or networks in the home network that sources, mailboxes, webhooks and
 *  imports may reach (everything else internal stays closed, S14); DOCS_ALLOW_INTERNAL_HOSTS adds to it on the server. */
function NetworkAccess() {
  const state = useLoad(() => http.get<{ allow_internal: string[]; from_env?: string[] }>('/network'), [])
  const [text, setText] = useState<string | null>(null)
  const [busy, run] = useBusy()
  if (!state.data) return null
  const saved = (state.data.allow_internal ?? []).join(', ')
  const value = text ?? saved
  const env = state.data.from_env ?? []
  return (
    <form className="card col" onSubmit={e => {
      e.preventDefault()
      const list = value.split(/[\s,;]+/).map(x => x.trim()).filter(Boolean)
      run(async () => { await http.post('/network', { allow_internal: list }); setText(null); state.reload() }, t('saved'))
    }}>
      <b>{t('networkInternal')}</b>
      <span className="small muted">{t('networkInternalHint')}</span>
      <div className="row">
        <input className="field grow" value={value} placeholder="nas.home.arpa, 192.168.178.20, 192.168.178.0/24" aria-label={t('networkInternal')} onChange={e => setText(e.target.value)} />
        <button className="btn" disabled={busy || value === saved}>{t('save')}</button>
      </div>
      {env.length > 0 && <span className="small muted">{t('networkInternalEnv', env.join(', '))}</span>}
    </form>
  )
}

const runResult = (r: { found?: number; new?: number; documents: number; failed: number; errors: string[] }) =>
  [t('fetchResult', r.found ?? r.new ?? 0, r.documents, r.failed), ...r.errors.slice(0, 3)].join(' · ')

export function SourcesPage({ mailAllowed }: { mailAllowed: boolean }) {
  const me = useMe()
  // Folder sources are the administrators' (they read server folders); everyone has their own mailboxes.
  const admin = !!me?.is_admin
  const state = useLoad(async () => {
    const [b, s] = await Promise.all([api.mailboxes(), admin ? api.sources() : Promise.resolve({ items: [] as Source[] })])
    return { boxes: b.items, srcs: s.items }
  }, [admin])
  const [form, setForm] = useState<string | null>(null)
  const [busy, run] = useBusy()
  const done = () => { setForm(null); state.reload() }
  const go = (fn: () => Promise<string>) => run(async () => { const text = await fn(); toast(text); changed('docs', 'counts'); state.reload() })
  return (
    <section className="col" style={{ gap: 22, maxWidth: 980 }}>
      <MailIn />
      {admin && <NetworkAccess />}
      <Load state={state}>{({ boxes, srcs }) => <>
        {admin && <div className="col">
          <div className="row"><h2 className="grow">{t('folderSources')}</h2><button className="btn" onClick={() => setForm('src-new')}>+ {t('newSource')}</button></div>
          <div className="small muted">{t('folderSourcesHint')}</div>
          {form === 'src-new' && <SourceForm onSaved={done} onCancel={() => setForm(null)} />}
          {srcs.map(x => form === x.id ? <SourceForm key={x.id} init={x} onSaved={done} onCancel={() => setForm(null)} /> : (
            <div key={x.id} className="card row">
              <b>{x.name}</b><span className="muted small grow break">{x.kind} · {x.path} · {x.enabled ? t('on') : t('off')}{x.last_run_at ? ` · ${t('lastRun')} ${fmtDate(x.last_run_at)}` : ''}</span>
              {x.last_error && <span className="small warn-text break" role="note">{x.last_error}</span>}
              <button className="btn" disabled={busy} onClick={() => go(async () => runResult(await api.runSource(x.id)))}>{t('fetch')}</button>
              <button className="btn ghost" onClick={() => setForm(x.id)}>{t('edit')}</button>
            </div>
          ))}
        </div>}
        <div className="col">
          <div className="row"><h2 className="grow">{t('mailboxes')}</h2>{mailAllowed && <button className="btn" onClick={() => setForm('box-new')}>+ {t('newMailbox')}</button>}</div>
          {!mailAllowed && <div className="muted">{t('erpMail')}</div>}
          {form === 'box-new' && <BoxForm onSaved={done} onCancel={() => setForm(null)} />}
          {boxes.map(b => form === b.id ? <BoxForm key={b.id} init={b} onSaved={done} onCancel={() => setForm(null)} /> : (
            <div key={b.id} className="card row">
              <b>{b.name}</b><span className="muted small grow break">{b.host}:{b.port ?? DEFAULT_PORT[b.security || 'ssl']} · {t(b.security === 'starttls' ? 'secStarttls' : b.security === 'none' ? 'secNone' : 'secSsl')} · {b.folder}{b.only_keyword ? ` · ${b.only_keyword}` : ''} · {b.read_only ? t('readOnly') : ''} {b.enabled ? t('on') : t('off')}</span>
              {b.last_error && <span className="small warn-text break" role="note">{b.last_error}</span>}
              <button className="btn" disabled={busy} onClick={() => go(async () => { const r = await api.testMailbox(b.id); return t('mailboxTestResult', r.messages, r.matching) })}>{t('test')}</button>
              <button className="btn" disabled={busy} onClick={() => go(async () => runResult(await api.fetchMailbox(b.id)))}>{t('fetch')}</button>
              <button className="btn ghost" onClick={() => setForm(b.id)}>{t('edit')}</button>
            </div>
          ))}
          <div className="small muted">{t('m365Hint')}</div>
        </div>
      </>}</Load>
    </section>
  )
}
