// Administration › People › Groups: a group gets read or write on entities like a person; its members inherit it.
// Personal spaces are opened to a group by their owner (Settings › General). With an external sign-in service a group can
// take its members from there (a group of the same name).
import { useState } from 'react'
import { api, type Group, type User } from '../api'
import { Load } from '../components/Load'
import { useBusy, useLoad } from '../lib/hooks'
import { groupsFromService, useMe, loadMe } from '../lib/session'
import { afterUndo, toast, toastError, useHidden } from '../lib/toast'
import { t, tMaybe } from '../i18n'

export function GroupsSettings({ users }: { users: User[] }) {
  const me = useMe()
  const state = useLoad(() => api.groups(), [])
  const [nu, setNu] = useState({ name: '', description: '' })
  const [busy, run] = useBusy()
  const hidden = useHidden()
  const external = groupsFromService(me)
  const reload = () => { state.reload(); loadMe().catch(() => undefined) }
  return (
    <div className="col">
      <h2>{t('grpTitle')}</h2>
      <div className="small muted">{t('grpHint')}</div>
      <Load state={state} empty={t('grpNone')} isEmpty={d => d.items.length === 0}>{({ items, entities = [], apps = [] }) => items.filter(g => !hidden.has(`group:${g.id}`)).map(g => (
        <GroupCard key={g.id} g={g} users={users} entities={entities} apps={apps} external={external} busy={busy} run={run} reload={reload} hidden={hidden} />
      ))}</Load>
      <form className="row" onSubmit={e => { e.preventDefault(); run(async () => { await api.saveGroup({ name: nu.name.trim(), description: nu.description.trim() || null }); setNu({ name: '', description: '' }); reload() }, t('saved')) }}>
        <input className="field" style={{ width: 200 }} placeholder={t('grpName')} aria-label={t('grpName')} value={nu.name} onChange={e => setNu({ ...nu, name: e.target.value })} />
        <input className="field grow" placeholder={t('grpDescription')} aria-label={t('grpDescription')} value={nu.description} onChange={e => setNu({ ...nu, description: e.target.value })} />
        <button className="btn" disabled={busy || !nu.name.trim()}>{t('grpCreate')}</button>
      </form>
    </div>
  )
}

type Run = <R>(fn: () => Promise<R>, ok?: string) => Promise<R | undefined>

function GroupCard({ g, users, entities, apps, external, busy, run, reload, hidden }: {
  g: Group; users: User[]; entities: { id: string; name: string }[]; apps: { id: string; name: string }[]; external: boolean; busy: boolean; run: Run; reload: () => void; hidden: Set<string>
}) {
  const [edit, setEdit] = useState<{ name: string; description: string } | null>(null)
  const members = g.members.filter(m => !hidden.has(`gm:${g.id}:${m.user_id}`))
  const nameOf = (sp: { name: string; kind: string }) => sp.kind === 'app' ? t('grpAppDocs', sp.name.toLowerCase()) : sp.name
  const spaces = g.spaces.filter(sp => !hidden.has(`gs:${g.id}:${sp.space_id}`))
  return (
    <div className="card col" style={{ gap: 8 }}>
      {edit ? (
        <form className="row" onSubmit={e => { e.preventDefault(); run(async () => { await api.saveGroup({ id: g.id, name: edit.name.trim(), description: edit.description.trim() || null, sync: g.sync }); setEdit(null); reload() }, t('saved')) }}>
          <input className="field" style={{ width: 200 }} aria-label={t('grpName')} value={edit.name} onChange={e => setEdit({ ...edit, name: e.target.value })} />
          <input className="field grow" aria-label={t('grpDescription')} value={edit.description} onChange={e => setEdit({ ...edit, description: e.target.value })} />
          <button className="btn primary" disabled={busy || !edit.name.trim()}>{t('save')}</button>
          <button type="button" className="btn ghost" onClick={() => setEdit(null)}>{t('cancel')}</button>
        </form>
      ) : (
        <div className="row card-line">
          <b>{g.name}</b><span className="small muted grow">{g.description}</span>
          <button className="btn sm ghost" onClick={() => setEdit({ name: g.name, description: g.description ?? '' })}>{t('edit')}</button>
          <button className="btn sm ghost" onClick={() => afterUndo(t('grpDeletedToast', g.name), `group:${g.id}`, async () => { await api.deleteGroup(g.id); reload() })}>{t('remove')}</button>
        </div>
      )}
      {external && (
        <label className="check small"><input type="checkbox" checked={g.sync} disabled={busy} onChange={e => run(async () => { await api.saveGroup({ id: g.id, name: g.name, description: g.description, sync: e.target.checked }); reload() }, t('saved'))} />{t('grpSync')}</label>
      )}
      <div className="row small" style={{ gap: 6 }}>
        <span className="muted">{t('grpMembers')}:</span>
        {members.map(m => (
          <span key={m.user_id} className="chip">{m.name}{m.active ? '' : ` (${t('grpInactive')})`}
            {!g.sync && <button className="x" aria-label={t('grpRemoveMember', m.name, g.name)} title={t('remove')}
              onClick={() => run(async () => {  // rights end at once; undo gives them back (third review)
                await api.groupMember(g.id, m.user_id, false); reload()
                toast(t('grpMemberRemovedToast', m.name, g.name), () => { api.groupMember(g.id, m.user_id, true).then(reload).catch(toastError) })
              })}>×</button>}
          </span>
        ))}
        {!g.sync && (
          <select className="field long" style={{ width: 260 }} value="" disabled={busy} aria-label={t('grpAddMember', g.name)} onChange={e => { const uid = e.target.value; if (uid) run(async () => { await api.groupMember(g.id, uid, true); reload() }, t('saved')) }}>
            <option value="">{t('grpAddMember', g.name)}…</option>
            {users.filter(u => !g.members.some(m => m.user_id === u.id)).map(u => <option key={u.id} value={u.id}>{u.name}</option>)}
          </select>
        )}
        {g.sync && <span className="muted">{t('grpSyncHint')}</span>}
      </div>
      <div className="row small" style={{ gap: 6 }}>
        <span className="muted">{t('grpSpaces')}:</span>
        {spaces.map(sp => (
          <span key={sp.space_id} className="chip">{nameOf(sp)}: {tMaybe(`acc_${sp.access}`) ?? sp.access}
            {(sp.kind === 'entity' || sp.kind === 'app') && <button className="x" aria-label={t('grpRemoveSpace', nameOf(sp), g.name)} title={t('remove')}
              onClick={() => run(async () => {
                const was = sp.access as 'read' | 'write'
                await api.spaceGroup(sp.space_id, g.id, 'none'); reload()
                toast(t('grpSpaceRemovedToast', nameOf(sp), g.name), () => { api.spaceGroup(sp.space_id, g.id, was).then(reload).catch(toastError) })
              })}>×</button>}
          </span>
        ))}
        <select className="field long" style={{ width: 260 }} value="" disabled={busy} aria-label={t('grpAddSpace', g.name)} onChange={e => { const [sid, acc] = e.target.value.split('|'); if (sid) run(async () => { await api.spaceGroup(sid, g.id, acc as 'read' | 'write'); reload() }, t('saved')) }}>
          <option value="">{t('grpAddSpace', g.name)}…</option>
          {entities.flatMap(en => {
            const has = g.spaces.find(x => x.space_id === en.id)
            return (['read', 'write'] as const).filter(a => has?.access !== a).map(a => <option key={en.id + a} value={`${en.id}|${a}`}>{en.name}: {t(a === 'read' ? 'acc_read' : 'acc_write')}</option>)
          })}
          {/* an app's documents, when the app allows it: read only */}
          {apps.filter(a => !g.spaces.some(x => x.space_id === a.id)).map(a => <option key={a.id} value={`${a.id}|read`}>{t('grpAppDocs', a.name)}: {t('acc_read')}</option>)}
        </select>
      </div>
    </div>
  )
}
