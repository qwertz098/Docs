// Settings › Sources: mail to Docs – the domain, the shared-inbox address, own and allowed addresses, the secret address.
import { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { api } from '../../api'
import { ErrorBox } from '../../components/Load'
import { http } from '../../lib/http'
import { saveFolderScript, type ScriptKind } from '../../lib/sendscript'
import { useBusy, useLoad } from '../../lib/hooks'
import { useMe } from '../../lib/session'
import { afterUndo, toast, toastError } from '../../lib/toast'
import { t } from '../../i18n'

type Inbox = { domain: string; require_sender: boolean; shared_addresses: string[]; own: Record<string, string[]>; allowed: Record<string, string[]>; pending?: Record<string, string[]> }
type Tried = { user: string | null; space?: string | null; tags: string[]; unknown: string[]; corrected: Record<string, string> }

const split = (v: string) => v.split(/[,;\s]+/).map(x => x.trim()).filter(Boolean)

/** The folder script with this link filled in: sends a folder to Docs, sub-folders as tags (tools/docs-send.*). */
function FolderScript({ link }: { link: string }) {
  const get = (kind: ScriptKind) => { try { saveFolderScript(kind, link) } catch (e) { toastError(e) } }
  return (
    <div className="col" style={{ gap: 4 }}>
      <b className="small">{t('sendScript')}</b>
      <div className="row">
        <button type="button" className="btn sm" onClick={() => get('bat')}>{t('sendScriptWindows')}</button>
        <button type="button" className="btn sm" onClick={() => get('sh')}>{t('sendScriptUnix')}</button>
      </div>
      <div className="small muted">{t('sendScriptHint')}</div>
    </div>
  )
}

export function MailIn() {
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
        {link.link && <FolderScript link={link.link} />}
      </div>
      <div className="card col" style={{ gap: 8 }}>
        <b>{t('mailInAddress')}</b>
        {admin && <div className="row">
          <label className="f">{t('mailInDomain')}<input className="field" style={{ width: 240, maxWidth: '100%' }} value={cfg.domain} placeholder="docs.example.com" onChange={e => setCfg({ ...cfg, domain: e.target.value })} /></label>
          <label className="f grow">{t('grpSharedAddresses')}<input className="field" value={shared} placeholder="eingang, inbox" onChange={e => setShared(e.target.value)} /></label>
          <button className="btn" disabled={busy} onClick={saveDomain}>{t('save')}</button>
        </div>}
        <form className="col" style={{ gap: 8 }} onSubmit={e => { e.preventDefault(); saveLists() }}>
          {admin && users.length > 1 && <label className="f" style={{ maxWidth: 280 }}>{t('grpListsOf')}
            <select className="field" value={person} onChange={e => setWho(e.target.value)}>{users.map(u => <option key={u.id} value={u.id}>{u.name}</option>)}</select></label>}
          <div className="row">
            <label className="f grow">{t('grpOwnAddresses')}<input className="field" value={lists.own} placeholder="ich@example.org, ich@example.net" onChange={e => setLists({ ...lists, own: e.target.value })} /></label>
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
          <button type="button" className="btn sm ghost" disabled={busy} onClick={() => afterUndo(t('rv3SecretRotateToast'), 'secret-rotate', async () => { await api.saveSecret({ enabled: true, only: sec.only, rotate: true }); state.reload() })}>{t('rv4SecretRotate')}</button>
          <button type="button" className="btn sm ghost" disabled={busy} onClick={() => save({ enabled: false, only: false })}>{t('rv3SecretOff')}</button>
        </div>
        <label className="check small"><input type="checkbox" checked={sec.only} disabled={busy} onChange={e => save({ enabled: true, only: e.target.checked })} />{t('rv3SecretOnly')}</label>
      </> : <div className="row"><button type="button" className="btn sm" disabled={busy} onClick={() => save({ enabled: true, only: false })}>{t('rv3SecretMake')}</button></div>}
    </div>
  )
}

