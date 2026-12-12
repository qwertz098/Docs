// Where documents come from: mailboxes (IMAP, standalone only) and folders (scanner share, WebDAV cloud folder,
// Microsoft 365: OneDrive and SharePoint with the owner's app registration, device-code sign-in, folder picker).
// Mailboxes take a port and the encryption (SSL/TLS, STARTTLS or none); the port follows the encryption unless set.
import { useEffect, useRef, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { api, type M365Browse, type Mailbox, type MailFolders, type Source } from '../api'
import { ErrorBox, Load } from '../components/Load'
import { changed } from '../lib/events'
import { fmtDate } from '../lib/docs'
import { ApiError, http } from '../lib/http'
import { useBusy, useLoad } from '../lib/hooks'
import { loadMe, useMe } from '../lib/session'
import { afterUndo, toast, toastError } from '../lib/toast'
import { t } from '../i18n'
import { differs, useUnsaved } from '../lib/unsaved'

/** Changing the address or the user of a source needs the password again (so it never goes to a new server unasked). */
const pwRequired = (e: unknown) => e instanceof ApiError && e.code === 'password_required'

const DEFAULT_PORT: Record<string, number> = { ssl: 993, starttls: 143, none: 143 }
const emptyBox = { name: '', host: '', port: '', security: 'ssl', username: '', password: '', folder: 'INBOX', only_keyword: '', interval_min: 15, read_only: true, sync_tags: true, store_mail: true, mark_filed: true, filed_keyword: 'DocsFiled', enabled: false }
const emptySrc = { name: '', kind: 'folder', path: '/consume', username: '', password: '', recursive: true, subfolder_tags: true, tags: '', after: 'move', interval_min: 5, enabled: false, shared_inbox: false, client_id: '', tenant: '' }
type M365Defaults = { client_id: string; tenant: string; cloud: string }
const PATH_OF: Record<string, string> = { folder: '/consume', webdav: 'https://cloud.example.org/remote.php/dav/files/me/Scans/', m365: '' }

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

function SourceForm({ init, defaults, onSaved, onCancel }: { init?: Source; defaults?: M365Defaults; onSaved: () => void; onCancel: () => void }) {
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
      <div className="row">{c('recursive', t('recursive'))}{c('subfolder_tags', t('subfolderTags'))}{c('shared_inbox', t('grpSourceShared'))}{c('enabled', t('enabled'))}</div>
      {!!x.shared_inbox && <div className="small muted">{t('grpSourceSharedHint')}</div>}
      <div className="row"><button className="btn primary" disabled={busy}>{t('save')}</button><button type="button" className="btn ghost" onClick={onCancel}>{t('cancel')}</button></div>
    </form>
  )
}

/** Microsoft 365: sign in with a device code (Docs polls until Microsoft confirms), then pick a drive and folder. */
function M365Panel({ src, onChange }: { src: Source; onChange: () => void }) {
  const [mode, setMode] = useState<'signin' | 'pick' | null>(null)
  const [busy, run] = useBusy()
  const m = src.m365
  if (!m) return null
  return (
    <div className="col" style={{ gap: 8, flexBasis: '100%' }}>
      <div className="row small">
        <span className="grow">{m.signed_in ? t('m365SignedInAs', m.account || '?') : t('m365NotSignedIn')}{m.signed_in && !m.writes && src.after !== 'keep' ? ` · ${t('m365NeedsWrite')}` : ''}</span>
        {!m.signed_in && <button className="btn sm primary" onClick={() => setMode('signin')}>{t('m365SignIn')}</button>}
        {m.signed_in && <button className="btn sm" onClick={() => setMode(mode === 'pick' ? null : 'pick')}>{t('m365ChooseFolder')}</button>}
        {m.signed_in && <button className="btn sm ghost" disabled={busy} onClick={() => run(async () => { await api.m365SignOut(src.id); onChange() }, t('m365SignedOut'))}>{t('m365SignOut')}</button>}
      </div>
      {mode === 'signin' && <M365SignIn base="sources" id={src.id} onDone={() => { setMode(null); onChange() }} onCancel={() => setMode(null)} />}
      {mode === 'pick' && <M365Picker src={src} onDone={() => { setMode(null); onChange() }} />}
    </div>
  )
}

/** Device-code sign-in for a Microsoft 365 source (`sources`) or an Outlook mailbox (`mailboxes`). */
function M365SignIn({ base, id, onDone, onCancel }: { base: 'sources' | 'mailboxes'; id: string; onDone: () => void; onCancel: () => void }) {
  const [code, setCode] = useState<{ user_code: string; verification_uri: string; interval: number } | null>(null)
  const [state, setState] = useState<string>('start')
  const [error, setError] = useState<unknown>(null)
  const timer = useRef<number | undefined>(undefined)
  const finished = useRef(onDone)
  useEffect(() => { finished.current = onDone })
  useEffect(() => {
    let live = true
    const poll = (every: number) => {
      timer.current = window.setTimeout(async () => {
        try {
          const r = await http.post<{ status: string; source?: Source; mailbox?: Mailbox }>(`/${base}/${id}/m365/poll`)
          if (!live) return
          if (r.status === 'pending') poll(every)
          else if (r.status === 'done') { toast(t('m365SignedInAs', (r.source ?? r.mailbox)?.m365?.account || '')); finished.current() }
          else setState(r.status)
        } catch (e) { if (live) setError(e) }
      }, every * 1000)
    }
    http.post<{ user_code: string; verification_uri: string; interval: number }>(`/${base}/${id}/m365/signin`).then(c => { if (!live) return; setCode(c); setState('waiting'); poll(Math.max(2, c.interval)) }).catch(e => { if (live) setError(e) })
    return () => { live = false; window.clearTimeout(timer.current) }
  }, [base, id])
  if (error) return <ErrorBox error={error} />
  return (
    <div className="card col" style={{ gap: 8 }} role="status">
      {!code && <span className="muted">{t('loading')}</span>}
      {code && state === 'waiting' && <>
        <span>{t('m365SignInSteps')}</span>
        <div className="row">
          <a className="btn sm" href={code.verification_uri} target="_blank" rel="noreferrer">{code.verification_uri}</a>
          <code className="mono" style={{ fontSize: '1.3em', letterSpacing: '0.1em' }}>{code.user_code}</code>
          <button className="btn sm ghost" onClick={async () => { try { await navigator.clipboard.writeText(code.user_code); toast(t('copied')) } catch { /* shown above */ } }}>{t('copy')}</button>
        </div>
        <span className="small muted">{t('m365SignInWaiting')}</span>
      </>}
      {state === 'declined' && <span className="warn-text">{t('m365SignInDeclined')}</span>}
      {state === 'expired' && <span className="warn-text">{t('m365SignInExpired')}</span>}
      <div className="row"><button className="btn sm ghost" onClick={onCancel}>{t('cancel')}</button></div>
    </div>
  )
}

function M365Picker({ src, onDone }: { src: Source; onDone: () => void }) {
  const [view, setView] = useState<M365Browse | null>(null)
  const [url, setUrl] = useState('')
  const [busy, run] = useBusy()
  const go = (b: { drive_id?: string | null; item_id?: string | null; url?: string | null }) => run(async () => setView(await api.m365Browse(src.id, b)))
  useEffect(() => { go(src.m365?.drive_id ? { drive_id: src.m365.drive_id, item_id: src.m365.item_id } : {}) }, [src.id]) // eslint-disable-line react-hooks/exhaustive-deps
  const here = view?.drive_id && view.item_id
  return (
    <div className="card col" style={{ gap: 8 }}>
      <form className="row" onSubmit={e => { e.preventDefault(); if (url.trim()) go({ url: url.trim() }) }}>
        <input className="field grow" value={url} placeholder="https://contoso.sharepoint.com/sites/Office/Shared Documents/Scans" aria-label={t('m365Address')} onChange={e => setUrl(e.target.value)} />
        <button className="btn sm" disabled={busy || !url.trim()}>{t('m365Open')}</button>
      </form>
      {view && !view.drive_id && <div className="col" style={{ gap: 4 }}>
        <b className="small">{t('m365Drives')}</b>
        {view.drives.map(d => <button key={d.id} className="btn ghost" style={{ justifyContent: 'flex-start' }} disabled={busy} onClick={() => go({ drive_id: d.id })}>{d.name}{d.owner ? ` · ${d.owner}` : ''} <span className="muted small">{d.kind}</span></button>)}
        {view.drives.length === 0 && <span className="muted small">{t('m365NoDrives')}</span>}
      </div>}
      {here && <>
        <div className="row small">
          <b className="grow break">{view.path}</b>
          <button className="btn sm ghost" disabled={busy} onClick={() => go(view.parent_id ? { drive_id: view.drive_id, item_id: view.parent_id } : {})}>↑ {t('m365Up')}</button>
          <button className="btn sm primary" disabled={busy} onClick={() => run(async () => { await api.m365Folder(src.id, view.drive_id!, view.item_id!); onDone() }, t('saved'))}>{t('m365UseFolder')}</button>
        </div>
        <div className="col" style={{ gap: 2 }}>
          {view.folders.map(f => <button key={f.id} className="btn ghost" style={{ justifyContent: 'flex-start' }} disabled={busy} onClick={() => go({ drive_id: view.drive_id, item_id: f.id })}>📁 {f.name}</button>)}
          {view.folders.length === 0 && <span className="muted small">{t('m365NoFolders')}</span>}
        </div>
      </>}
    </div>
  )
}

type M365Defaults2 = { client_id: string; tenant: string; cloud: string } | undefined
const mapText = (m: Record<string, string>) => Object.entries(m).map(([k, v]) => `${k} = ${v}`).join('\n')
const parseMap = (text: string) => Object.fromEntries(text.split('\n').map(l => l.split('=')).filter(p => p[0]?.trim()).map(p => [p[0].trim(), (p[1] ?? '').trim()]))

/** Outlook over Microsoft Graph: like an IMAP mailbox, but signed in with a device code; categories become tags. */
function M365BoxForm({ init, defaults, onSaved, onCancel }: { init?: Mailbox; defaults?: M365Defaults2; onSaved: () => void; onCancel: () => void }) {
  const m = init?.m365
  const [b, setB] = useState<Record<string, unknown>>({ name: init?.name ?? 'Outlook', client_id: m?.client_id ?? defaults?.client_id ?? '', tenant: m?.tenant ?? defaults?.tenant ?? 'common',
    after: m?.after ?? 'keep', move_to: m?.move_to ?? 'Docs-abgelegt', category: m?.category ?? 'Docs', only_category: m?.only_category ?? '', categories: mapText(m?.categories ?? {}),
    sync_tags: init?.sync_tags ?? true, store_mail: init?.store_mail ?? true, interval_min: init?.interval_min ?? 15, enabled: init?.enabled ?? false })
  const [start] = useState(b)
  useUnsaved(differs(b, start))
  const [busy, run] = useBusy()
  const f = (k: string, label: string, type = 'text', hint?: string) => (
    <label className="f">{label}<input className="field" type={type} value={String(b[k] ?? '')} placeholder={hint} onChange={e => setB({ ...b, [k]: type === 'number' ? Number(e.target.value) : e.target.value })} /></label>
  )
  const c = (k: string, label: string) => <label className="check"><input type="checkbox" checked={!!b[k]} onChange={e => setB({ ...b, [k]: e.target.checked })} />{label}</label>
  return (
    <form className="card col" onSubmit={e => {
      e.preventDefault()
      run(async () => { await api.saveM365Mailbox({ ...b, id: init?.id ?? null, only_category: String(b.only_category || '') || null, categories: parseMap(String(b.categories ?? '')) }); onSaved() }, t('saved'))
    }}>
      <div className="kv">
        {f('name', t('name'))}
        {f('client_id', t('m365ClientId'), 'text', '00000000-0000-0000-0000-000000000000')}
        {f('tenant', t('m365Tenant'), 'text', 'common')}
        <label className="f">{t('m365MailAfter')}<select className="field" value={String(b.after)} onChange={e => setB({ ...b, after: e.target.value })}>
          <option value="keep">{t('m365MailAfterKeep')}</option><option value="move">{t('m365MailAfterMove')}</option>
          <option value="read">{t('m365MailAfterRead')}</option><option value="category">{t('m365MailAfterCategory')}</option>
        </select></label>
        {b.after === 'move' && f('move_to', t('m365MailMoveTo'))}
        {b.after === 'category' && f('category', t('m365MailCategory'))}
        {f('only_category', t('m365MailOnlyCategory'), 'text', 'Docs')}
        {f('interval_min', t('interval'), 'number')}
      </div>
      <label className="f">{t('m365MailCategories')}
        <textarea className="field" rows={3} value={String(b.categories ?? '')} placeholder={'Rechnung = Rechnung\nPrivat ='} onChange={e => setB({ ...b, categories: e.target.value })} />
      </label>
      {!!m?.seen_categories?.length && <div className="small muted">{t('m365MailSeen', m.seen_categories.join(', '))}</div>}
      <div className="small muted">{t('m365MailFormHint')}</div>
      <div className="row">{c('sync_tags', t('m365MailSyncTags'))}{c('store_mail', t('storeMail'))}{c('enabled', t('enabled'))}</div>
      <div className="row"><button className="btn primary" disabled={busy}>{t('save')}</button><button type="button" className="btn ghost" onClick={onCancel}>{t('cancel')}</button></div>
    </form>
  )
}

function M365BoxPanel({ box, onChange }: { box: Mailbox; onChange: () => void }) {
  const [mode, setMode] = useState<'signin' | 'pick' | null>(null)
  const [busy, run] = useBusy()
  const m = box.m365
  if (!m) return null
  return (
    <div className="col" style={{ gap: 8, flexBasis: '100%' }}>
      <div className="row small">
        <span className="grow">{m.signed_in ? t('m365SignedInAs', m.account || '?') : t('m365NotSignedIn')}</span>
        {!m.signed_in && <button className="btn sm primary" onClick={() => setMode('signin')}>{t('m365SignIn')}</button>}
        {m.signed_in && <button className="btn sm" onClick={() => setMode(mode === 'pick' ? null : 'pick')}>{t('m365ChooseFolder')}</button>}
        {m.signed_in && <button className="btn sm ghost" disabled={busy} onClick={() => run(async () => { await api.m365MailSignOut(box.id); onChange() }, t('m365SignedOut'))}>{t('m365SignOut')}</button>}
      </div>
      {mode === 'signin' && <M365SignIn base="mailboxes" id={box.id} onDone={() => { setMode(null); onChange() }} onCancel={() => setMode(null)} />}
      {mode === 'pick' && <M365MailPicker box={box} onDone={() => { setMode(null); onChange() }} />}
    </div>
  )
}

function M365MailPicker({ box, onDone }: { box: Mailbox; onDone: () => void }) {
  const [view, setView] = useState<MailFolders | null>(null)
  const [busy, run] = useBusy()
  const go = (folder?: string | null) => run(async () => setView(await api.m365MailFolders(box.id, folder)))
  useEffect(() => { go(box.m365?.folder_id) }, [box.id]) // eslint-disable-line react-hooks/exhaustive-deps
  return (
    <div className="card col" style={{ gap: 8 }}>
      {view?.folder_id && <div className="row small">
        <b className="grow break">{view.path}</b>
        <button className="btn sm ghost" disabled={busy} onClick={() => go(view.parent_id)}>↑ {t('m365Up')}</button>
        <button className="btn sm primary" disabled={busy} onClick={() => run(async () => { await api.m365MailFolder(box.id, view.folder_id!); onDone() }, t('saved'))}>{t('m365UseFolder')}</button>
      </div>}
      {view && !view.folder_id && <b className="small">{t('m365MailFolders')}</b>}
      <div className="col" style={{ gap: 2 }}>
        {view?.folders.map(f => <button key={f.id} className="btn ghost" style={{ justifyContent: 'flex-start' }} disabled={busy} onClick={() => go(f.id)}>✉ {f.name}{f.total != null ? <span className="muted small"> · {f.total}</span> : null}</button>)}
        {view && view.folders.length === 0 && <span className="muted small">{t('m365NoFolders')}</span>}
      </div>
    </div>
  )
}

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

type Inbox = { domain: string; require_sender: boolean; shared_addresses: string[]; own: Record<string, string[]>; allowed: Record<string, string[]>; pending?: Record<string, string[]> }
type Tried = { user: string | null; space?: string | null; tags: string[]; unknown: string[]; corrected: Record<string, string> }

const split = (v: string) => v.split(/[,;\s]+/).map(x => x.trim()).filter(Boolean)

function MailIn() {
  const [cfg, setCfg] = useState<Inbox | null>(null)
  const [who, setWho] = useState('')
  const [draft, setDraft] = useState<{ person: string; own: string; allowed: string } | null>(null)
  const [shared, setShared] = useState('')
  const admin = !!useMe()?.is_admin
  const state = useLoad(async () => {
    const [l, c, m, u] = await Promise.all([http.get<{ link?: string | null; code: string; mail_domain: string }>('/intake-link'), http.get<Inbox>('/inbox'),
      http.get<{ id: string; login: string; is_admin: boolean }>('/me'), admin ? api.users().then(r => r.items) : Promise.resolve([])])
    setCfg(c); setShared((c.shared_addresses ?? []).join(', '))
    return { link: l, me: m, users: u }
  }, [admin])
  const [addr, setAddr] = useState('')
  const [tried, setTried] = useState<Tried | null>(null)
  const [busy, run] = useBusy()
  const [params, setParams] = useSearchParams()
  const token = params.get('confirm')
  useEffect(() => {  // the link from the confirmation mail: /settings/sources?confirm=…
    if (!token) return
    setParams(p => { p.delete('confirm'); return p }, { replace: true })
    api.confirmOwn(token).then(() => { toast(t('rv3OwnConfirmed')); state.reload() }).catch(toastError)
  }, [token]) // eslint-disable-line react-hooks/exhaustive-deps
  const person = who || state.data?.me.id || ''
  if (state.error) return <ErrorBox error={state.error} onRetry={state.reload} />
  if (!state.data || !cfg) return null
  const pending = cfg.pending?.[person] ?? []
  const { link, me, users } = state.data
  // what is typed for the chosen person, else their saved lists
  const lists = draft && draft.person === person ? draft : { person, own: [...(cfg.own[person] ?? []), ...(cfg.pending?.[person] ?? [])].join(', '), allowed: (cfg.allowed[person] ?? []).join(', ') }
  const setLists = (v: { own: string; allowed: string }) => setDraft({ ...v, person })
  const saveLists = () => run(async () => {
    const r = await api.saveSenders({ user_id: person, own: split(lists.own), allowed: split(lists.allowed) })
    setDraft(null); state.reload()
    if (r.pending.length) toast(t(r.confirm_by === 'mail' ? 'rv3OwnPendingMail' : 'rv3OwnPendingAdmin', r.pending.join(', ')))
  }, t('saved'))
  const saveDomain = () => run(async () => { await http.post('/inbox', { domain: cfg.domain, require_sender: cfg.require_sender, shared_addresses: split(shared) }); state.reload() }, t('saved'))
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
        {admin && <div className="row">
          <label className="f">{t('mailInDomain')}<input className="field" style={{ width: 240 }} value={cfg.domain} placeholder="docs.example.com" onChange={e => setCfg({ ...cfg, domain: e.target.value })} /></label>
          <label className="f grow">{t('grpSharedAddresses')}<input className="field" value={shared} placeholder="eingang, inbox" onChange={e => setShared(e.target.value)} /></label>
          <button className="btn" disabled={busy} onClick={saveDomain}>{t('save')}</button>
        </div>}
        <form className="col" style={{ gap: 8 }} onSubmit={e => { e.preventDefault(); saveLists() }}>
          {admin && users.length > 1 && <label className="f" style={{ maxWidth: 280 }}>{t('grpListsOf')}
            <select className="field" value={person} onChange={e => setWho(e.target.value)}>{users.map(u => <option key={u.id} value={u.id}>{u.name}</option>)}</select></label>}
          <div className="row">
            <label className="f grow">{t('grpOwnAddresses')}<input className="field" value={lists.own} placeholder="ich@example.org, ich@gmx.de" onChange={e => setLists({ ...lists, own: e.target.value })} /></label>
            <label className="f grow">{t('mailInSenders')}<input className="field" value={lists.allowed} placeholder={t('sendersExample')} onChange={e => setLists({ ...lists, allowed: e.target.value })} /></label>
            <button className="btn primary" disabled={busy}>{t('save')}</button>
          </div>
          <div className="small muted">{t('grpOwnAddressesHint')}</div>
          {pending.length > 0 && <div className="col small" style={{ gap: 4 }} role="note">
            {pending.map(a => <div key={a} className="row">
              <span className="chip warn">{a}</span><span className="muted grow">{t('rv3OwnPending')}</span>
              {admin && <button type="button" className="btn sm" disabled={busy} onClick={() => run(async () => { await api.approveOwn(person, a, true); state.reload() }, t('saved'))}>{t('rv3OwnApprove')}</button>}
              {admin && <button type="button" className="btn sm ghost" disabled={busy} onClick={() => run(async () => { await api.approveOwn(person, a, false); state.reload() }, t('saved'))}>{t('rv3OwnDrop')}</button>}
            </div>)}
          </div>}
        </form>
        {(!who || who === me.id) && <SecretAddress domain={cfg.domain} />}
        <div className="small muted">{t('mailInExample')} <code className="break">{example}</code></div>
        {cfg.shared_addresses.length > 0 && <div className="small muted">{t('grpSharedAddressHint', `${cfg.shared_addresses[0]}@${cfg.domain || 'docs.example.com'}`)}</div>}
        <div className="small muted">{t('grpMarkersHint')} <code className="break">Fwd: Stromrechnung @{me.login} #steuer</code></div>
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

/** S15 mitigation: a secret personal mail-in address (sender addresses can be forged); optionally @name/#tag markers count
 *  only on mails to it. */
function SecretAddress({ domain }: { domain: string }) {
  const state = useLoad(() => api.secret(), [])
  const [busy, run] = useBusy()
  if (!state.data) return null
  const sec = state.data
  const save = (b: { enabled: boolean; only: boolean; rotate?: boolean }) => run(async () => { await api.saveSecret(b); state.reload() }, t('saved'))
  return (
    <div className="col" style={{ gap: 6 }}>
      <b className="small">{t('rv3SecretTitle')}</b>
      <span className="small muted">{t('rv3SecretHint')}</span>
      {sec.local ? <>
        <div className="row">
          <input className="field grow mono" readOnly value={sec.address ?? `${sec.local}@${domain || '…'}`} aria-label={t('rv3SecretTitle')} onFocus={e => e.target.select()} />
          <button type="button" className="btn sm ghost" disabled={busy} onClick={() => afterUndo(t('rv3SecretRotateToast'), 'secret-rotate', async () => { await api.saveSecret({ enabled: true, only: sec.only, rotate: true }); state.reload() })}>{t('intakeRotate')}</button>
          <button type="button" className="btn sm ghost" disabled={busy} onClick={() => save({ enabled: false, only: false })}>{t('rv3SecretOff')}</button>
        </div>
        <label className="check small"><input type="checkbox" checked={sec.only} disabled={busy} onChange={e => save({ enabled: true, only: e.target.checked })} />{t('rv3SecretOnly')}</label>
      </> : <div><button type="button" className="btn sm" disabled={busy} onClick={() => save({ enabled: true, only: false })}>{t('rv3SecretMake')}</button></div>}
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
