// The "To" of reminders, workflow steps and contract deadlines: the choices (people, spaces, groups) and their names.
import { api, type Target, type Targets } from '../api'
import { useLoad } from './hooks'
import { t } from '../i18n'

/** The choices for the field, loaded once per page (and per space, when only people of that space may be addressed). */
export function useTargets(spaceId?: string | null) {
  return useLoad<Targets>(() => api.reminderTargets(spaceId), [spaceId ?? ''])
}

export function targetLabel(x: Target, targets?: Targets | null): string {
  if (x.type === 'person') {
    const p = targets?.people.find(u => u.id === x.id)
    return p ? (p.id === targets?.me ? t('rmMe', p.name) : p.name) : '?'
  }
  if (x.type === 'group') return t('rmGroup', targets?.groups.find(g => g.id === x.id)?.name ?? '?')
  if (x.type === 'doc_space') return x.who === 'read' ? t('rmDocSpaceRead') : t('rmDocSpaceWrite')
  const name = targets?.spaces.find(s => s.id === x.id)?.name ?? '?'
  return x.who === 'read' ? t('rmSpaceRead', name) : t('rmSpaceWrite', name)
}
