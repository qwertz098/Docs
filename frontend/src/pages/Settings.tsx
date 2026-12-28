// Settings: the personal tabs (general, sources, filing, workflows, reminders, OpenTodo, learned). The administration (people,
// AI, backup, …) is a page of its own (pages/Admin.tsx); its old addresses /settings/<tab> lead there.
import { Suspense, useEffect, useRef, useState } from 'react'
import { Link, Navigate, NavLink, useLocation, useParams } from 'react-router-dom'
import { api, type Letterhead, type PdfPassword } from '../api'
import { PasswordForm, ServiceAccount } from '../components/Auth'
import { confirmDialog } from '../components/Dialog'
import { HelpLink } from '../components/HelpLink'
import { DESKTOP, usePdfViewerChoice } from '../lib/working'
import { COLOURS, ICON_STYLES, SCHEMES, useColour, useIconStyle, useTheme, type Colour, type IconStyle, type Look, type Scheme } from '../lib/themes'
import { ErrorBox, Load, NotFound } from '../components/Load'
import { http } from '../lib/http'
import { useBusy, useLoad, useMedia, usePageTitle } from '../lib/hooks'
import { canSignOut, chooseLang, loadMe, managesPasswords, useMe, viaSession, type Space } from '../lib/session'
import { isAdminTab } from '../lib/admin'
import { signOut } from '../lib/signout'
import { useUnsaved } from '../lib/unsaved'
import { toast, toastError, useHidden } from '../lib/toast'
import { fmtDate, getLang, LANGUAGES, languageName, t, tMaybe, type Key } from '../i18n'
import { DesktopDevices } from './Devices'
import { FilingPage } from './Filing'
import { LearnedPage } from './Learned'
import { OpenTodoPage } from './OpenTodo'
import { RemindersPage } from './Reminders'
import { SourcesPage } from './Sources'
import { WorkflowsPage } from './Workflows'

const TABS: [string, Key][] = [['', 'general'], ['sources', 'sourcesNav'], ['filing', 'filing'], ['workflows', 'workflows'], ['reminders', 'reminders'], ['opentodo', 'otNav'], ['learned', 'rv3Learned']]
// The help topic that explains each tab (General has one "?" per section instead).
const HELP: Record<string, string> = { learned: 'learned', sources: 'mail', filing: 'filing', workflows: 'workflows', reminders: 'reminders', opentodo: 'opentodo' }

export function SettingsPage() {
  const { tab = '' } = useParams()
  const where = useLocation()
  const me = useMe()
  useEffect(() => { if (!me) loadMe().catch(() => undefined) }, [me])
  const label = TABS.find(([k]) => k === tab)?.[1]
  usePageTitle(label ? `${t(label)} · ${t('settings')}` : t('settings'))
  // the administration has its own page since 2026-12-14: old links (help, notifications, bookmarks) lead there
  if (isAdminTab(tab)) return <Navigate to={`/admin/${tab}${where.search}${where.hash}`} replace />
  if (!label) return <NotFound />
  const body = tab === 'filing' ? <FilingPage />
    : tab === 'workflows' ? <WorkflowsPage />
      : tab === 'reminders' ? <RemindersPage />
        : tab === 'sources' ? <SourcesPage mailAllowed={true} />
          : tab === 'opentodo' ? <OpenTodoPage />
          : tab === 'learned' ? <LearnedPage /> : <GeneralSettings />
  return (
    <section className="col" style={{ gap: 18, maxWidth: 1100 }}>
      <div className="page-head"><h1>{t('settings')}</h1>{HELP[tab] && <HelpLink topic={HELP[tab]} />}</div>
      <TabsNav label={t('settings')} base="/settings" tabs={TABS} />
      <Suspense fallback={<p className="muted loading" role="status">{t('loading')}</p>}>{body}</Suspense>
    </section>
  )
}

/** The row of tabs of Settings and of Administration (left-aligned; scrolls sideways on the phone). */
export function TabsNav({ label, base, tabs }: { label: string; base: string; tabs: [string, Key][] }) {
  // on the phone the row scrolls sideways: the open tab is always in view
  const nav = useRef<HTMLElement>(null), { pathname } = useLocation()
  useEffect(() => {
    const row = nav.current, tab = row?.querySelector<HTMLElement>('.settings-tab.active')
    if (row && tab) row.scrollLeft += tab.getBoundingClientRect().left - row.getBoundingClientRect().left - (row.clientWidth - tab.offsetWidth) / 2
  }, [pathname])
  return (
    <nav ref={nav} className="settings-tabs" aria-label={label}>
      <div className="settings-tab-group">
        {tabs.map(([k, l]) => <NavLink key={k} end to={`${base}${k ? '/' + k : ''}`} className={({ isActive }) => `settings-tab${isActive ? ' active' : ''}`}>{t(l)}</NavLink>)}
      </div>
    </nav>
  )
}

// Countries offered for the tax year (the server knows the tax year start; every other country: 1 January).
const COUNTRIES = ['AT', 'AU', 'BE', 'BG', 'CA', 'CH', 'CN', 'CY', 'CZ', 'DE', 'DK', 'EE', 'ES', 'FI', 'FR', 'GB', 'GR', 'HK', 'HR', 'HU', 'IE',
  'IN', 'IS', 'IT', 'JP', 'KR', 'LI', 'LT', 'LU', 'LV', 'MC', 'MT', 'NL', 'NO', 'NZ', 'PH', 'PL', 'PT', 'RO', 'SE', 'SI', 'SK', 'TW', 'US', 'ZA']
type Region = { country?: string | null; stored: boolean; tax_year_start: string; current: [string, string]; last: [string, string] }

/** The country: tax year of the built-in tax views, IBANs abroad. Not set: from the language setting. */
function CountrySetting() {
  const state = useLoad(() => http.get<Region>('/settings/region'), [])
  const [busy, run] = useBusy()
  const names = (() => { try { return new Intl.DisplayNames([getLang()], { type: 'region' }) } catch { return null } })()
  const name = (c: string) => names?.of(c) ?? c
  const save = (country: string) => run(async () => { await http.post('/settings/region', { country: country || null }); state.reload() }, t('saved'))
  return (
    <Load state={state}>{r => (
      <div className="col" style={{ gap: 6 }}>
        <div className="row">
          <label className="row small grow">{t('country')}
            <select className="field" style={{ width: 240 }} disabled={busy} value={r.stored ? r.country ?? '' : ''} onChange={e => save(e.target.value)}>
              <option value="">{t('countryFromLocale', r.country ? name(r.country) : '—')}</option>
              {[...COUNTRIES].sort((a, b) => name(a).localeCompare(name(b))).map(c => <option key={c} value={c}>{name(c)}</option>)}
            </select>
          </label>
          <HelpLink topic="pay" />
        </div>
        <div className="small muted">{t('countryHint')} {t('taxYear', fmtDate(r.current[0]), fmtDate(r.current[1]))}</div>
      </div>
    )}</Load>
  )
}

function GeneralSettings() {
  const me = useMe()
  const users = useLoad(async () => (me?.is_admin ? (await api.users()).items : []), [me?.is_admin])
  const groups = useLoad(async () => (await api.groups()).items, [])
  const [entity, setEntity] = useState('')
  const [pwOpen, setPwOpen] = useState(false)
  const [busy, run] = useBusy()
  if (!me) return <p className="muted loading" role="status">{t('loading')}</p>
  const reloadMe = () => { loadMe().catch(toastError) }
  const ownPassword = managesPasswords(me) && me.has_password !== false
  return (
    <section className="col" style={{ gap: 22, maxWidth: 980 }}>
      <div className="row">
        <span className="muted small grow">{me.name} · {me.auth === 'none' ? t('singleUser') : me.login}</span>
        <label className="row small">{t('language')}
          <select className="field" style={{ width: 160 }} value={getLang()} onChange={e => void chooseLang(e.target.value)}>
            {LANGUAGES.map(code => <option key={code} value={code}>{languageName(code)}</option>)}
          </select>
        </label>
        <HelpLink topic="languages" />
      </div>
      <CountrySetting />
      <ThemeSetting />
      <ViewerSetting />
      {canSignOut(me) && (
        <div className="col">
          <div className="row"><h2 className="grow">{t('signInSection')}</h2><HelpLink topic="security" /></div>
          {ownPassword && (pwOpen
            ? <div className="card col"><b>{t('changePassword')}</b><PasswordForm onDone={() => { setPwOpen(false); toast(t('passwordChanged')) }} /></div>
            : null)}
          <div className="row">
            {ownPassword && !pwOpen && <button className="btn" onClick={() => setPwOpen(true)}>{t('changePassword')}</button>}
            {me.auth_portal_url && <a className="btn" href={me.auth_portal_url} target="_blank" rel="noreferrer">{t('secondFactorSetup')} ↗</a>}
            <button className="btn" onClick={() => signOut().catch(toastError)}>{t('signOut')}</button>
            {viaSession(me) && <button className="btn ghost" onClick={async () => { if (await confirmDialog(t('signOutAll'), { text: t('signOutAllHint'), ok: t('signOutAll') })) signOut(true).catch(toastError) }}>{t('signOutAll')}</button>}
          </div>
          {me.auth_portal_url && <div className="small muted">{t('secondFactorHint')}</div>}
          {me.oidc && <ServiceAccount name={me.oidc.name} linked={me.oidc.linked} hasPassword={ownPassword} onChange={() => { reloadMe(); toast(t('saved')) }} />}
        </div>
      )}
      <DesktopDevices />
      {me.drop_folder && (
        <div className="col">
          <div className="row"><h2 className="grow">{t('grpDropFolder')}</h2><HelpLink topic="scan" /></div>
          <div className="card row"><code className="mono break grow">{me.drop_folder}</code>
            <button className="btn sm" onClick={() => navigator.clipboard?.writeText(me.drop_folder!).then(() => toast(t('copied'))).catch(() => undefined)}>{t('copy')}</button></div>
          <div className="small muted">{t('grpDropFolderHint')}</div>
        </div>
      )}
      <div className="col">
        <div className="row"><h2 className="grow">{t('spaces')}</h2><HelpLink topic="people" /></div>
        <div className="small muted">{t('spacesHint')}</div>
        {users.error ? <ErrorBox error={users.error} onRetry={users.reload} /> : null}
        {me.spaces.map(s => (
          <div key={s.id} className="card col">
            <div className="row"><b className="grow">{s.kind === 'inbox' ? t('grpSharedInbox') : s.name}</b><span className="chip">{s.kind === 'personal' ? t('personal') : s.kind === 'inbox' ? t('grpSharedInbox') : t('entity')}</span><span className="chip">{tMaybe(`acc_${s.access}`) ?? s.access}</span></div>
            {s.kind === 'inbox' ? <div className="small muted">{t('grpSharedInboxSpaceHint')}</div> : <>
            <SpaceAccess space={s} meId={me.id} users={users.data ?? []} groups={groups.data ?? []} onChange={reloadMe}
              mayShare={s.kind === 'personal' ? s.access === 'owner' : s.access === 'write' || me.is_admin} />
            </>}
            <div className="row small space-tools">
              {s.kind !== 'inbox' && (s.kind === 'personal' ? s.access === 'owner' : s.access === 'write') && <SpaceLetterhead space={s} />}
              {(s.access === 'owner' || s.access === 'write' || me.is_admin) && <SpacePdfPasswords space={s} />}
            </div>
          </div>
        ))}
        <form className="row" onSubmit={e => { e.preventDefault(); if (entity.trim()) run(async () => { await http.post('/entities', { name: entity.trim() }); setEntity(''); reloadMe() }, t('saved')) }}>
          <input className="field" style={{ width: 260 }} value={entity} placeholder={t('newEntity')} onChange={e => setEntity(e.target.value)} aria-label={t('newEntity')} />
          <button className="btn" disabled={busy || !entity.trim()}>{t('create')}</button>
        </form>
      </div>
    </section>
  )
}

const HEAD_FIELDS: [keyof Letterhead, Key, string][] = [['name', 'name', 'organization'], ['street', 'rpStreet', 'street-address'], ['postal_code', 'rpPostal', 'postal-code'],
  ['city', 'rpCity', 'address-level2'], ['country', 'country', 'country-name'], ['email', 'email', 'email'], ['phone', 'phone', 'tel'], ['signature', 'rpSignature', 'name']]

/** The address replies written in this space are signed with (own personal space, or an entity one may write in). */
function SpaceLetterhead({ space }: { space: Space }) {
  const [x, setX] = useState<Letterhead | null>(null)
  const [start, setStart] = useState<Letterhead | null>(null)
  const [busy, run] = useBusy()
  useUnsaved(!!x && !!start && JSON.stringify(x) !== JSON.stringify(start))
  if (!x) return <button className="btn sm ghost" onClick={() => run(async () => { const h = await api.letterhead(space.id); setX(h); setStart(h) })}>✉ {t('rpAddress')}</button>
  return (
    <form className="col space-open" style={{ gap: 6 }} onSubmit={e => { e.preventDefault(); run(async () => { const { stored: _s, may_edit: _m, ...b } = x; void _s; void _m; const h = await api.saveLetterhead(b); setX(null); setStart(h) }, t('saved')) }}>
      <b className="small">✉ {t('rpAddress')}</b>
      <div className="small muted">{t('rpAddressHint')}</div>
      <div className="kv">{HEAD_FIELDS.map(([k, label, auto]) => (
        <label key={k} className="f">{t(label)}<input className="field" autoComplete={auto} value={String(x[k] ?? '')} placeholder={k === 'name' ? space.name : k === 'signature' ? t('rpSignatureHint') : ''}
          onChange={e => setX({ ...x, [k]: e.target.value })} /></label>
      ))}</div>
      <div className="row"><button className="btn primary sm" disabled={busy || !x.may_edit}>{t('save')}</button><button type="button" className="btn ghost sm" onClick={() => setX(null)}>{t('cancel')}</button></div>
    </form>
  )
}

/** Passwords remembered when opening locked PDFs in this space (administrators and who may write in it): by name, with
 * created, last used and documents opened – the value is never sent – and "Forget". */
function SpacePdfPasswords({ space }: { space: Space }) {
  const [items, setItems] = useState<PdfPassword[] | null>(null)
  const [busy, run] = useBusy()
  const load = () => run(async () => setItems(await api.pdfPasswords(space.id)))
  if (!items) return <button className="btn sm ghost" disabled={busy} onClick={() => void load()}>🔑 {t('pdfPwList')}</button>
  return (
    <div className="col pdf-passwords space-open" style={{ gap: 6 }}>
      <b className="small">🔑 {t('pdfPwList')}</b>
      <div className="small muted">{t('pdfPwListHint')}</div>
      {items.length === 0 && <div className="small muted">{t('pdfPwNone')}</div>}
      {items.map(x => (
        <div key={x.id} className="row small" style={{ flexWrap: 'wrap' }}>
          <b>{x.label}</b>
          <span className="chip">{x.scope === 'space' ? t('pdfPwScopeSpace') : x.document_id ? <Link to={`/documents/${x.document_id}`}>{x.document_title ?? t('pdfPwScopeDoc')}</Link> : t('pdfPwScopeDoc')}</span>
          {!x.usable && <span className="chip" style={{ color: 'var(--bad)', borderColor: 'var(--bad)' }}>{t('pdfPwUnusable')}</span>}
          <span className="muted grow">{t('pdfPwCreated', fmtDate(x.created_at), x.created_by)}{x.last_used_at ? ` · ${t('pdfPwUsed', fmtDate(x.last_used_at))}` : ''} · {t('pdfPwOpened', x.opened_count)}{x.scope === 'space' && (x.stored_opened || x.stored_pending) ? ` · ${t(x.stored_pending ? 'pdfStoredPending' : 'pdfStoredOpened', x.stored_opened ?? 0)}` : ''}</span>
          <button className="btn ghost sm" disabled={busy} onClick={async () => {
            if (await confirmDialog(t('pdfPwForget'), { text: `${x.label}: ${t('pdfPwForgetHint')}`, ok: t('pdfPwForget'), danger: true }))
              void run(async () => { await api.forgetPdfPassword(x.id); setItems(await api.pdfPasswords(space.id)) }, t('pdfPwForgotten'))
          }}>{t('pdfPwForget')}</button>
        </div>
      ))}
      <div className="row"><button type="button" className="btn ghost sm" onClick={() => setItems(null)}>{t('close')}</button></div>
    </div>
  )
}

/** Who has access to a space – people and groups as one row of chips – and, for who may share it, one search field
 * for people and groups with "reads" / "writes" next to it. A select with every person twice did not scale
 * (owner: „was wenn viele user?“); long rows fold after FOLD chips. */
const FOLD = 8
function SpaceAccess({ space, meId, users, groups, mayShare, onChange }: {
  space: Space; meId: string; users: { id: string; name: string }[]; groups: { id: string; name: string }[]; mayShare: boolean; onChange: () => void
}) {
  const hidden = useHidden()
  const [busy, run] = useBusy()
  const [all, setAll] = useState(false)
  const [q, setQ] = useState<string | null>(null)
  const [acc, setAcc] = useState<'read' | 'write'>('read')
  const members = space.members.filter(m => !hidden.has(`${space.id}:${m.user_id}`))
  const have = (space.groups ?? []).filter(g => !hidden.has(`sg:${space.id}:${g.group_id}`))
  const setUser = (uid: string, a: string) => http.post(`/spaces/${space.id}/members`, { user_id: uid, access: a })
  const chips = [
    ...members.map(m => (
      <span key={'u' + m.user_id} className="chip">{m.name}: <Access value={m.access} may={mayShare} busy={busy} what={m.name}
          onSwitch={a => run(async () => { await setUser(m.user_id, a); onChange() }, t('saved'))} />
        {mayShare && <button className="x" aria-label={t('removeMember', m.name, space.name)} title={t('remove')}
          onClick={() => run(async () => {  // the right ends at once; undo gives it back
            await setUser(m.user_id, 'none'); onChange()
            toast(t('memberRemovedToast', m.name, space.name), () => { setUser(m.user_id, m.access).then(onChange).catch(toastError) })
          })}>×</button>}
      </span>)),
    ...have.map(g => (
      <span key={'g' + g.group_id} className="chip">{t('grpChip', g.name)}: <Access value={g.access} may={mayShare} busy={busy} what={g.name}
          onSwitch={a => run(async () => { await api.spaceGroup(space.id, g.group_id, a); onChange() }, t('saved'))} />
        {mayShare && <button className="x" aria-label={t('grpRemoveSpace', space.name, g.name)} title={t('remove')}
          onClick={() => run(async () => {
            await api.spaceGroup(space.id, g.group_id, 'none'); onChange()
            toast(t('grpSpaceRemovedToast', space.name, g.name), () => { api.spaceGroup(space.id, g.group_id, g.access as 'read' | 'write').then(onChange).catch(toastError) })
          })}>×</button>}
      </span>)),
  ]
  const candidates = [
    ...users.filter(u => u.id !== meId && !space.members.some(m => m.user_id === u.id)).map(u => ({ key: 'u' + u.id, label: u.name, add: () => setUser(u.id, acc) })),
    ...groups.filter(g => !(space.groups ?? []).some(x => x.group_id === g.id)).map(g => ({ key: 'g' + g.id, label: t('grpChip', g.name), add: () => api.spaceGroup(space.id, g.id, acc) })),
  ]
  const needle = (q ?? '').trim().toLowerCase()
  const hits = candidates.filter(c => c.label.toLowerCase().includes(needle)).slice(0, 8)
  const pick = (c: typeof candidates[number]) => run(async () => { await c.add(); setQ(null); onChange() }, t('saved'))
  if (!chips.length && (!mayShare || !candidates.length)) return null
  return (
    <div className="col" style={{ gap: 6 }}>
      <div className="row small">
        {all ? chips : chips.slice(0, FOLD)}
        {chips.length > FOLD && <button className="btn ghost sm" onClick={() => setAll(!all)}>{all ? t('showLess') : t('moreCount', chips.length - FOLD)}</button>}
        {mayShare && candidates.length > 0 && q === null && <button className="btn ghost sm" onClick={() => setQ('')} aria-label={t('shareSpace', space.name)}>+ {t('share')}</button>}
      </div>
      {mayShare && q !== null && (
        <div className="col share-find" style={{ gap: 6 }}>
          <div className="row small">
            <input className="field grow" autoFocus value={q} placeholder={t('shareFind')} aria-label={t('shareSpace', space.name)} disabled={busy}
              onChange={e => setQ(e.target.value)} onKeyDown={e => { if (e.key === 'Enter' && needle && hits[0]) { e.preventDefault(); void pick(hits[0]) } if (e.key === 'Escape') setQ(null) }} />
            <select className="field" style={{ width: 'auto' }} value={acc} onChange={e => setAcc(e.target.value as 'read' | 'write')} aria-label={t('shareAccess')}>
              <option value="read">{t('acc_read')}</option><option value="write">{t('acc_write')}</option>
            </select>
            <button className="btn ghost sm" onClick={() => setQ(null)}>{t('cancel')}</button>
          </div>
          <div className="row small">
            {hits.map(c => <button key={c.key} className="btn sm" disabled={busy} onClick={() => void pick(c)}>{c.label}</button>)}
            {!hits.length && <span className="muted">{t('shareNoMatch')}</span>}
            {candidates.filter(c => c.label.toLowerCase().includes(needle)).length > hits.length && <span className="muted">{t('shareTypeMore')}</span>}
          </div>
        </div>
      )}
    </div>
  )
}

/** Colour scheme and look of the suite (wb-themes), icon style and Docs' own "more colour", in this browser; takes effect at once. */
function ThemeSetting() {
  const th = useTheme()
  const ic = useIconStyle()
  const co = useColour()
  return (
    <div className="row">
      <label className="row small">{t('thScheme')}
        <select className="field" style={{ width: 'auto' }} value={th.scheme} onChange={e => th.setScheme(e.target.value as Scheme)} data-testid="theme-scheme">
          {SCHEMES.map(s => <option key={s} value={s}>{t(`th_${s}`)}</option>)}
        </select>
      </label>
      <label className="row small">{t('thLook')}
        <select className="field" style={{ width: 'auto' }} value={th.look} onChange={e => th.setLook(e.target.value as Look)} data-testid="theme-look" title={t('thLookHint')}>
          <option value="standard">{t('th_standard')}</option>
          <option value="contrast">{t('th_contrast')}</option>
        </select>
      </label>
      <label className="row small">{t('icStyle')}
        <select className="field" style={{ width: 'auto' }} value={ic.style} onChange={e => ic.setStyle(e.target.value as IconStyle)} data-testid="icon-style" title={t('icStyleHint')}>
          {ICON_STYLES.map(s => <option key={s} value={s}>{t(`ic_${s}`)}</option>)}
        </select>
      </label>
      <label className="row small">{t('coColour')}
        <select className="field" style={{ width: 'auto' }} value={co.colour} onChange={e => co.setColour(e.target.value as Colour)} data-testid="colour-setting" title={t('coColourHint')}>
          {COLOURS.map(c => <option key={c} value={c}>{t(`co_${c}`)}</option>)}
        </select>
      </label>
    </div>
  )
}

/** A member's or group's access in a space; one click switches between read and write. */
function Access({ value, may, busy, what, onSwitch }: { value: string; may: boolean; busy: boolean; what: string; onSwitch: (a: 'read' | 'write') => void }) {
  const label = tMaybe(`acc_${value}`) ?? value
  if (!may || (value !== 'read' && value !== 'write')) return <>{label}</>
  const next = value === 'read' ? 'write' : 'read'
  return <button className="link" disabled={busy} onClick={() => onSwitch(next)} title={t('accSwitch', what, t(`acc_${next}`))}>{label}</button>
}

/** How documents are shown at the desktop, in this browser: page pictures or the browser's PDF viewer with the working
 * version (owner 2026-12-16: „in einstelung viewer wählbar“). Phones always get the page pictures. */
function ViewerSetting() {
  const [pdf, setPdf] = usePdfViewerChoice()
  const desktop = useMedia(DESKTOP)
  if (!desktop) return null  // phones and tablets always show page pictures
  return (
    <div className="row">
      <label className="row small grow">{t('wkViewer')}
        <select className="field" style={{ width: 'auto' }} value={pdf ? 'pdf' : 'pictures'} onChange={e => setPdf(e.target.value === 'pdf')} data-testid="viewer-setting">
          <option value="pictures">{t('wkViewerPictures')}</option>
          <option value="pdf">{t('wkViewerPdf')}</option>
        </select>
      </label>
      <HelpLink topic="documents" />
    </div>
  )
}
