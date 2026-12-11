// The "To" field of reminders, workflow steps and contract deadlines: people, the people of a space (everyone who may
// read it, or only who may write), groups, and for workflows the people of the document's own space. Docs works out
// who that is when the reminder is sent, so a later change of a group or a space counts; each person is told once.
import type { Target, Targets } from '../api'
import { targetLabel } from '../lib/recipients'
import { t } from '../i18n'

const enc = (x: Target) => [x.type, x.id ?? '', x.who ?? ''].join('|')
const dec = (v: string): Target => {
  const [type, id, who] = v.split('|')
  return { type: type as Target['type'], ...(id ? { id } : {}), ...(who ? { who: who as 'read' | 'write' } : {}) }
}

export function RecipientsField({ value, onChange, targets, docSpace = false, emptyLabel, disabled = false, label }: {
  value: Target[]; onChange: (v: Target[]) => void; targets: Targets | null | undefined; docSpace?: boolean
  emptyLabel?: string; disabled?: boolean; label?: string
}) {
  const have = new Set(value.map(enc))
  const opt = (x: Target) => have.has(enc(x)) ? null : <option key={enc(x)} value={enc(x)}>{targetLabel(x, targets)}</option>
  return (
    <div className="row small recipients" role="group" aria-label={label ?? t('rmTo')}>
      <b>{label ?? t('rmTo')}</b>
      {value.length === 0 && <span className="chip muted">{emptyLabel ?? t('rmCreator')}</span>}
      {value.map(x => (
        <span key={enc(x)} className="chip">{targetLabel(x, targets)}
          {!disabled && <button type="button" className="x" aria-label={`${t('remove')}: ${targetLabel(x, targets)}`} title={t('remove')}
            onClick={() => onChange(value.filter(y => enc(y) !== enc(x)))}>×</button>}
        </span>
      ))}
      {!disabled && targets && (
        <select className="field" style={{ width: 200 }} value="" aria-label={`${label ?? t('rmTo')}: ${t('rmAdd')}`} onChange={e => { if (e.target.value) onChange([...value, dec(e.target.value)]) }}>
          <option value="">{t('rmAdd')}</option>
          <optgroup label={t('rmPeople')}>{targets.people.map(p => opt({ type: 'person', id: p.id }))}</optgroup>
          {docSpace && <optgroup label={t('rmDocSpace')}>{(['read', 'write'] as const).map(who => opt({ type: 'doc_space', who }))}</optgroup>}
          {targets.spaces.length > 0 && <optgroup label={t('rmSpaces')}>{targets.spaces.flatMap(s => (['read', 'write'] as const).map(who => opt({ type: 'space', id: s.id, who })))}</optgroup>}
          {targets.groups.length > 0 && <optgroup label={t('rmGroups')}>{targets.groups.map(g => opt({ type: 'group', id: g.id }))}</optgroup>}
        </select>
      )}
    </div>
  )
}
