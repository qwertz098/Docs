// Where documents come from: mailboxes (IMAP, standalone only) and folders (scanner share, WebDAV cloud folder).
// Mailboxes take a port and the encryption (SSL/TLS, STARTTLS or none); the port follows the encryption unless set.
import { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { api, type Mailbox, type Source } from '../api'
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
const emptySrc = { name: '', kind: 'folder', path: '/consume', username: '', password: '', recursive: true, subfolder_tags: true, tags: '', after: 'move', interval_min: 5, enabled: false, shared_inbox: false }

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
      <div className="row">{c('recursive', t('recursive'))}{c('subfolder_tags', t('subfolderTags'))}{c('shared_inbox', t('grpSourceShared'))}{c('enabled', t('enabled'))}</div>
      {!!x.shared_inbox && <div className="small muted">{t('grpSourceSharedHint')}</div>}
      <div className="row"><button className="btn primary" disabled={busy}>{t('save')}</button><button type="button" className="btn ghost" onClick={onCancel}>{t('cancel')}</button></div>
    </form>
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
      {admin && <ScanSettingsCard />}
      <Load state={state}>{({ boxes, srcs }) => <>
        {admin && <div className="col">
          <div className="row"><h2 className="grow">{t('folderSources')}</h2><button className="btn" onClick={() => setForm('src-new')}>+ {t('newSource')}</button></div>
          <div className="small muted">{t('folderSourcesHint')}</div>
          {form === 'src-new' && <SourceForm onSaved={done} onCancel={() => setForm(null)} />}
          {srcs.map(x => form === x.id ? <SourceForm key={x.id} init={x} onSaved={done} onCancel={() => setForm(null)} /> : (
            <div key={x.id} className="card row">
              <b>{x.name}</b>{x.shared_inbox && <span className="chip">{t('grpSharedInbox')}</span>}<span className="muted small grow break">{x.kind} · {x.path} · {x.enabled ? t('on') : t('off')}{x.last_run_at ? ` · ${t('lastRun')} ${fmtDate(x.last_run_at)}` : ''}</span>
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
