// Settings: the personal tabs (general, sources, filing, workflows, reminders, OpenTodo, learned). The administration (people,
// AI, backup, …) is a page of its own (pages/Admin.tsx); its old addresses /settings/<tab> lead there.
import { Suspense, useEffect, useState } from 'react'
import { Link, Navigate, NavLink, useLocation, useParams } from 'react-router-dom'
import { api, type Letterhead, type PdfPassword } from '../api'
import { PasswordForm } from '../components/Auth'
import { confirmDialog } from '../components/Dialog'
import { HelpLink } from '../components/HelpLink'
import { ErrorBox, Load, NotFound } from '../components/Load'
import { http } from '../lib/http'
import { useBusy, useLoad, usePageTitle } from '../lib/hooks'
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
  return (
    <nav className="settings-tabs" aria-label={label}>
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
  const hidden = useHidden()
  if (!me) return <p className="muted loading" role="status">{t('loading')}</p>
  const reloadMe = () => { loadMe().catch(toastError) }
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
      {canSignOut(me) && (
        <div className="col">
          <div className="row"><h2 className="grow">{t('signInSection')}</h2><HelpLink topic="security" /></div>
          {managesPasswords(me) && (pwOpen
            ? <div className="card col"><b>{t('changePassword')}</b><PasswordForm onDone={() => { setPwOpen(false); toast(t('passwordChanged')) }} /></div>
            : null)}
          <div className="row">
            {managesPasswords(me) && !pwOpen && <button className="btn" onClick={() => setPwOpen(true)}>{t('changePassword')}</button>}
            {me.auth_portal_url && <a className="btn" href={me.auth_portal_url} target="_blank" rel="noreferrer">{t('secondFactorSetup')} ↗</a>}
            <button className="btn" onClick={() => signOut().catch(toastError)}>{t('signOut')}</button>
            {viaSession(me) && <button className="btn ghost" onClick={async () => { if (await confirmDialog(t('signOutAll'), { text: t('signOutAllHint'), ok: t('signOutAll') })) signOut(true).catch(toastError) }}>{t('signOutAll')}</button>}
          </div>
          {me.auth_portal_url && <div className="small muted">{t('secondFactorHint')}</div>}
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
            <div className="row small">
              {s.members.filter(mm => !hidden.has(`${s.id}:${mm.user_id}`)).map(mm => (
                <span key={mm.user_id} className="chip">{mm.name}: {tMaybe(`acc_${mm.access}`) ?? mm.access}
                  {(s.kind === 'personal' ? s.access === 'owner' : s.access === 'write' || me.is_admin) && <button className="x" aria-label={t('removeMember', mm.name, s.name)} title={t('remove')}
                    onClick={() => run(async () => {  // the right ends at once; undo gives it back
                      await http.post(`/spaces/${s.id}/members`, { user_id: mm.user_id, access: 'none' }); reloadMe()
                      toast(t('memberRemovedToast', mm.name, s.name), () => { http.post(`/spaces/${s.id}/members`, { user_id: mm.user_id, access: mm.access }).then(reloadMe).catch(toastError) })
                    })}>×</button>}
                </span>
              ))}
              {(s.access === 'owner' || s.access === 'write' || me.is_admin) && s.kind !== 'inbox' && (users.data ?? []).length > 0 && (
                <select className="field" style={{ width: 220 }} value="" disabled={busy} aria-label={t('shareSpace', s.name)} onChange={e => { const [uid, acc] = e.target.value.split('|'); if (uid) run(async () => { await http.post(`/spaces/${s.id}/members`, { user_id: uid, access: acc }); reloadMe() }, t('saved')) }}>
                  <option value="">{t('share')}…</option>
                  {(users.data ?? []).filter(u => u.id !== me.id && !s.members.some(mm => mm.user_id === u.id)).flatMap(u => [
                    <option key={u.id + 'r'} value={`${u.id}|read`}>{u.name}: {t('acc_read')}</option>,
                    <option key={u.id + 'w'} value={`${u.id}|write`}>{u.name}: {t('acc_write')}</option>])}
                </select>
              )}
            </div>
            <SpaceGroups space={s} groups={groups.data ?? []} mayShare={s.kind === 'personal' ? s.access === 'owner' : s.access === 'write' || me.is_admin} onChange={reloadMe} />
            {(s.kind === 'personal' ? s.access === 'owner' : s.access === 'write') && <SpaceLetterhead space={s} />}
            </>}
            {(s.access === 'owner' || s.access === 'write' || me.is_admin) && <SpacePdfPasswords space={s} />}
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
  if (!x) return <div className="row small"><button className="btn sm ghost" onClick={() => run(async () => { const h = await api.letterhead(space.id); setX(h); setStart(h) })}>✉ {t('rpAddress')}</button></div>
  return (
    <form className="col" style={{ gap: 6 }} onSubmit={e => { e.preventDefault(); run(async () => { const { stored: _s, may_edit: _m, ...b } = x; void _s; void _m; const h = await api.saveLetterhead(b); setX(null); setStart(h) }, t('saved')) }}>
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
  if (!items) return <div className="row small"><button className="btn sm ghost" disabled={busy} onClick={() => void load()}>🔑 {t('pdfPwList')}</button></div>
  return (
    <div className="col pdf-passwords" style={{ gap: 6 }}>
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

/** The groups with access to a space; who may share it adds or removes them (personal spaces: only the owner). */
function SpaceGroups({ space, groups, mayShare, onChange }: { space: Space; groups: { id: string; name: string }[]; mayShare: boolean; onChange: () => void }) {
  const hidden = useHidden()
  const [busy, run] = useBusy()
  const have = (space.groups ?? []).filter(g => !hidden.has(`sg:${space.id}:${g.group_id}`))
  if (!have.length && (!mayShare || !groups.length)) return null
  return (
    <div className="row small">
      {have.map(g => (
        <span key={g.group_id} className="chip">{t('grpChip', g.name)}: {tMaybe(`acc_${g.access}`) ?? g.access}
          {mayShare && <button className="x" aria-label={t('grpRemoveSpace', space.name, g.name)} title={t('remove')}
            onClick={() => run(async () => {
              await api.spaceGroup(space.id, g.group_id, 'none'); onChange()
              toast(t('grpSpaceRemovedToast', space.name, g.name), () => { api.spaceGroup(space.id, g.group_id, g.access as 'read' | 'write').then(onChange).catch(toastError) })
            })}>×</button>}
        </span>
      ))}
      {mayShare && groups.length > 0 && (
        <select className="field" style={{ width: 220 }} value="" disabled={busy} aria-label={t('grpShareSpace', space.name)} onChange={e => { const [gid, acc] = e.target.value.split('|'); if (gid) run(async () => { await api.spaceGroup(space.id, gid, acc as 'read' | 'write'); onChange() }, t('saved')) }}>
          <option value="">{t('grpShareSpace', space.name)}…</option>
          {groups.flatMap(g => (['read', 'write'] as const).filter(a => (space.groups ?? []).find(x => x.group_id === g.id)?.access !== a).map(a =>
            <option key={g.id + a} value={`${g.id}|${a}`}>{t('grpChip', g.name)}: {t(a === 'read' ? 'acc_read' : 'acc_write')}</option>))}
        </select>
      )}
    </div>
  )
}
