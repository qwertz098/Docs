// Where documents come from: mail to Docs and the intake link, the WebDAV intake (a folder to copy files into), mailboxes
// (IMAP, standalone only) and folders (scanner share, WebDAV cloud folder,
// Microsoft 365: OneDrive and SharePoint with the owner's app registration, device-code sign-in, folder picker).
// Mailboxes take a port and the encryption (SSL/TLS, STARTTLS or none); the port follows the encryption unless set.
import { useState } from 'react'
import { api, type Source } from '../api'
import { Load } from '../components/Load'
import { changed } from '../lib/events'
import { fmtDate } from '../lib/docs'
import { http } from '../lib/http'
import { useBusy, useLoad } from '../lib/hooks'
import { loadMe, useMe } from '../lib/session'
import { toast } from '../lib/toast'
import { t } from '../i18n'
import { BoxForm, SourceForm } from './sources/forms'
import { DEFAULT_PORT } from './sources/shared'
import { M365Panel, M365BoxForm, M365BoxPanel } from './sources/m365'
import { MailIn } from './sources/mailin'
import { DavCard } from './sources/dav'

/** Administrators: who sees the shared inbox of the central scanner, and the personal drop folders. */
function ScanSettingsCard() {
  const state = useLoad(() => api.scanSettings(), [])
  const [busy, run] = useBusy()
  if (!state.data) return null
  const cur = state.data
  const save = (b: { inbox_visibility?: string; personal_folders?: boolean }) => run(async () => { await api.saveScanSettings({ inbox_visibility: cur.inbox_visibility, personal_folders: cur.personal_folders, ...b }); state.reload(); loadMe().catch(() => undefined) }, t('saved'))
  return (
    <div className="card col">
      <b>{t('grpSharedInbox')}</b>
      <span className="small muted">{t('grpSharedInboxHint')}</span>
      <label className="f" style={{ maxWidth: 360 }}>{t('grpVisibility')}
        <select className="field" value={cur.inbox_visibility} disabled={busy} onChange={e => save({ inbox_visibility: e.target.value })}>
          <option value="admins">{t('grpVisibilityAdmins')}</option><option value="all">{t('grpVisibilityAll')}</option>
        </select>
      </label>
      {cur.inbox_visibility === 'all' && <span className="small warnbox" role="note">{t('rv3InboxAllHint')}</span>}
      <b>{t('grpDropFolders')}</b>
      <label className="check"><input type="checkbox" checked={cur.personal_folders} disabled={busy} onChange={e => save({ personal_folders: e.target.checked })} />{t('grpDropFoldersOn')}</label>
      <span className="small muted">{t('grpDropFoldersHint', (r => r.includes('\\') ? `${r}\\<login>\\` : `${r}/<login>/`)(cur.personal_root ?? '/consume/personal'))}</span>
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
    const [b, s] = await Promise.all([api.mailboxes(), admin ? api.sources() : Promise.resolve({ items: [] as Source[], m365_defaults: undefined })])
    return { boxes: b.items, srcs: s.items, defaults: s.m365_defaults, mailDefaults: b.m365_defaults }
  }, [admin])
  const [form, setForm] = useState<string | null>(null)
  const [busy, run] = useBusy()
  const done = () => { setForm(null); state.reload() }
  const go = (fn: () => Promise<string>) => run(async () => { const text = await fn(); toast(text); changed('docs', 'counts'); state.reload() })
  return (
    <section className="col" style={{ gap: 22, maxWidth: 980 }}>
      <MailIn />
      <DavCard />
      {admin && <NetworkAccess />}
      {admin && <ScanSettingsCard />}
      <Load state={state}>{({ boxes, srcs, defaults, mailDefaults }) => <>
        {admin && <div className="col">
          <div className="row"><h2 className="grow">{t('folderSources')}</h2><button className="btn" onClick={() => setForm('src-new')}>+ {t('newSource')}</button></div>
          <div className="small muted">{t('folderSourcesHint')}</div>
          {form === 'src-new' && <SourceForm defaults={defaults} onSaved={done} onCancel={() => setForm(null)} />}
          {srcs.map(x => form === x.id ? <SourceForm key={x.id} init={x} onSaved={done} onCancel={() => setForm(null)} /> : (
            <div key={x.id} className="card row" style={{ flexWrap: 'wrap' }}>
              <b>{x.name}</b>{x.shared_inbox && <span className="chip">{t('grpSharedInbox')}</span>}<span className="muted small grow break">{x.kind === 'm365' ? t('kindM365') : x.kind} · {x.path || (x.kind === 'm365' ? t('m365NoFolder') : '')} · {x.enabled ? t('on') : t('off')}{x.last_run_at ? ` · ${t('lastRun')} ${fmtDate(x.last_run_at)}` : ''}</span>
              {x.last_error && <span className="small warn-text break" role="note">{x.last_error}</span>}
              <button className="btn" disabled={busy || (x.kind === 'm365' && !(x.m365?.signed_in && x.m365.item_id))} onClick={() => go(async () => runResult(await api.runSource(x.id)))}>{t('fetch')}</button>
              <button className="btn ghost" onClick={() => setForm(x.id)}>{t('edit')}</button>
              {x.kind === 'm365' && <M365Panel src={x} onChange={state.reload} />}
            </div>
          ))}
        </div>}
        <div className="col">
          <div className="row"><h2 className="grow">{t('mailboxes')}</h2>{mailAllowed && <><button className="btn" onClick={() => setForm('box-new')}>+ {t('newMailbox')}</button><button className="btn" onClick={() => setForm('m365-new')}>+ {t('m365MailNew')}</button></>}</div>
          {!mailAllowed && <div className="muted">{t('erpMail')}</div>}
          {form === 'box-new' && <BoxForm onSaved={done} onCancel={() => setForm(null)} />}
          {form === 'm365-new' && <M365BoxForm defaults={mailDefaults} onSaved={done} onCancel={() => setForm(null)} />}
          {boxes.map(b => form === b.id ? (b.kind === 'm365-mail' ? <M365BoxForm key={b.id} init={b} onSaved={done} onCancel={() => setForm(null)} /> : <BoxForm key={b.id} init={b} onSaved={done} onCancel={() => setForm(null)} />) : (
            <div key={b.id} className="card row" style={{ flexWrap: 'wrap' }}>
              <b>{b.name}</b>{b.kind === 'm365-mail'
                ? <span className="muted small grow break">{t('m365MailKind')} · {b.folder || t('m365NoFolder')}{b.only_keyword ? ` · ${b.only_keyword}` : ''} · {b.enabled ? t('on') : t('off')}</span>
                : <span className="muted small grow break">{b.host}:{b.port ?? DEFAULT_PORT[b.security || 'ssl']} · {t(b.security === 'starttls' ? 'secStarttls' : b.security === 'none' ? 'secNone' : 'secSsl')} · {b.folder}{b.only_keyword ? ` · ${b.only_keyword}` : ''} · {b.read_only ? t('readOnly') : ''} {b.enabled ? t('on') : t('off')}</span>}
              {(b.tags ?? []).map(x => <span key={x} className="chip small">{x}</span>)}
              {b.last_error && <span className="small warn-text break" role="note">{b.last_error}</span>}
              <button className="btn" disabled={busy} onClick={() => go(async () => { const r = await api.testMailbox(b.id); return t('mailboxTestResult', r.messages, r.matching) })}>{t('test')}</button>
              <button className="btn" disabled={busy} onClick={() => go(async () => runResult(await api.fetchMailbox(b.id)))}>{t('fetch')}</button>
              <button className="btn ghost" onClick={() => setForm(b.id)}>{t('edit')}</button>
              {b.kind === 'm365-mail' && <M365BoxPanel box={b} onChange={state.reload} />}
            </div>
          ))}
        </div>
      </>}</Load>
    </section>
  )
}
