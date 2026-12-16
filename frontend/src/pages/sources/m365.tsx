// Settings › Sources: Microsoft 365 – device-code sign-in, folder picker for OneDrive/SharePoint, Outlook mailboxes.
import { useEffect, useRef, useState } from 'react'
import { api, type M365Browse, type Mailbox, type MailFolders, type Source } from '../../api'
import { ErrorBox } from '../../components/Load'
import { http } from '../../lib/http'
import { useBusy } from '../../lib/hooks'
import { toast } from '../../lib/toast'
import { t } from '../../i18n'
import { differs, useUnsaved } from '../../lib/unsaved'

/** "a, b, c" → ["a", "b", "c"] (the mailbox's own tags) */
const splitTags = (v: unknown) => String(v ?? '').split(',').map(x => x.trim()).filter(Boolean)

/** Microsoft 365: sign in with a device code (Docs polls until Microsoft confirms), then pick a drive and folder. */
export function M365Panel({ src, onChange }: { src: Source; onChange: () => void }) {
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
export function M365SignIn({ base, id, onDone, onCancel }: { base: 'sources' | 'mailboxes'; id: string; onDone: () => void; onCancel: () => void }) {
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

export function M365Picker({ src, onDone }: { src: Source; onDone: () => void }) {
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
export function M365BoxForm({ init, defaults, onSaved, onCancel }: { init?: Mailbox; defaults?: M365Defaults2; onSaved: () => void; onCancel: () => void }) {
  const m = init?.m365
  const [b, setB] = useState<Record<string, unknown>>({ name: init?.name ?? 'Outlook', client_id: m?.client_id ?? defaults?.client_id ?? '', tenant: m?.tenant ?? defaults?.tenant ?? 'common',
    after: m?.after ?? 'keep', move_to: m?.move_to ?? 'Docs-abgelegt', category: m?.category ?? 'Docs', only_category: m?.only_category ?? '', categories: mapText(m?.categories ?? {}),
    sync_tags: init?.sync_tags ?? true, store_mail: init?.store_mail ?? false, interval_min: init?.interval_min ?? 15, enabled: init?.enabled ?? false,
    tags: (init?.tags ?? []).join(', ') })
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
      run(async () => { await api.saveM365Mailbox({ ...b, id: init?.id ?? null, only_category: String(b.only_category || '') || null, categories: parseMap(String(b.categories ?? '')), tags: splitTags(b.tags) }); onSaved() }, t('saved'))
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
        {f('tags', t('tags'), 'text', t('mailboxTagsExample'))}
        {f('interval_min', t('interval'), 'number')}
      </div>
      <label className="f">{t('m365MailCategories')}
        <textarea className="field" rows={3} value={String(b.categories ?? '')} placeholder={'Rechnung = Rechnung\nPrivat ='} onChange={e => setB({ ...b, categories: e.target.value })} />
      </label>
      {!!m?.seen_categories?.length && <div className="small muted">{t('m365MailSeen', m.seen_categories.join(', '))}</div>}
      <div className="small muted">{t('m365MailFormHint')}</div>
      <div className="small muted">{t('mailboxTagsHint')}</div>
      <div className="row">{c('sync_tags', t('m365MailSyncTags'))}{c('store_mail', t('storeMail'))}{c('enabled', t('enabled'))}</div>
      <div className="row"><button className="btn primary" disabled={busy}>{t('save')}</button><button type="button" className="btn ghost" onClick={onCancel}>{t('cancel')}</button></div>
    </form>
  )
}

export function M365BoxPanel({ box, onChange }: { box: Mailbox; onChange: () => void }) {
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

export function M365MailPicker({ box, onDone }: { box: Mailbox; onDone: () => void }) {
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

