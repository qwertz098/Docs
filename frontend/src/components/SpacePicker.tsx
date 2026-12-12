// Choosing a space: where new documents go (upload, scan, share), and on the document page where it lies (move).
import { writableSpaces, setTargetSpace, targetSpace, useTargetSpace } from '../lib/space'
import { useMe } from '../lib/session'
import { t } from '../i18n'

/** "Store in": shown only when the person may write in more than one space. */
export function TargetSpacePicker() {
  const me = useMe()
  useTargetSpace()
  const list = writableSpaces(me?.spaces)
  if (list.length < 2) return null
  return (
    <label className="f small" style={{ maxWidth: 280 }}>{t('rv3StoreIn')}
      <select className="field" value={targetSpace(me?.spaces) ?? ''} onChange={e => setTargetSpace(e.target.value)}>
        <option value="">{t('rv3MySpace')}</option>
        {list.filter(s => s.access !== 'owner').map(s => <option key={s.id} value={s.id}>{s.name}</option>)}
      </select>
    </label>
  )
}

/** The document's space; people who may write there and in another space move it. */
export function DocSpace({ spaceId, readOnly, onMove }: { spaceId?: string | null; readOnly: boolean; onMove: (id: string) => void }) {
  const me = useMe()
  const here = me?.spaces.find(s => s.id === spaceId)
  const list = writableSpaces(me?.spaces)
  if (!here) return null
  if (readOnly || list.length < 2 || !list.some(s => s.id === spaceId)) {
    return <span className="chip" title={t('spaces')}>{here.name}{readOnly ? ` · ${t('acc_read')}` : ''}</span>
  }
  return (
    <select className="field" style={{ width: 'auto' }} aria-label={t('rv3MoveTo')} title={t('rv3MoveTo')} value={spaceId ?? ''} onChange={e => onMove(e.target.value)}>
      {list.map(s => <option key={s.id} value={s.id}>{s.name}</option>)}
    </select>
  )
}
