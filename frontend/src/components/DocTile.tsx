import { Link } from 'react-router-dom'
import { originalUrl, thumbUrl, type DocSummary } from '../api'
import { dragOut, fmtDate, tagLabel } from '../lib/docs'
import { fmtAmount } from '../lib/format'
import { customText } from '../lib/custom'
import { t } from '../i18n'

/** A document in a grid: preview, title, partner, date, amount, tags; with `onSelect` a tick box for batch editing
 * (Shift extends the selection from the last tick, also with the keyboard: Shift+Space). */
export function DocTile({ d, selected, onSelect }: { d: DocSummary; selected?: boolean; onSelect?: (range: boolean) => void }) {
  const tile = (
    <Link to={`/documents/${d.id}`} className={`tile ${selected ? 'selected' : ''}`} onDragStart={e => dragOut(e, originalUrl(d.id), `${d.title}.pdf`)}>
      <div className="thumb"><img src={thumbUrl(d.id, d.rotation?.['1'] ?? 0)} alt="" loading="lazy" onError={e => { (e.target as HTMLImageElement).style.visibility = 'hidden' }} /></div>
      <div className="meta">
        <div className="t" title={d.title}>{d.title}</div>
        <div className="small muted">{[d.correspondent, fmtDate(d.doc_date), fmtAmount(d.amount, d.currency)].filter(Boolean).join(' · ') || fmtDate(d.created_at)}</div>
        {(d.custom_fields?.length || d.asn_label) ? <div className="small muted cf-line ellipsis">
          {[d.asn_label, ...(d.custom_fields ?? []).slice(0, 3).map(c => `${c.name}: ${customText(c)}`)].filter(Boolean).join(' · ')}
        </div> : null}
        <div className="dots">{d.tags.map(x => <span key={x.id} className="chip mini" style={{ ['--c' as string]: x.color }}><i className="dot" />{tagLabel(x)}</span>)}</div>
        {d.snippet && <div className="snippet">{d.snippet}</div>}
      </div>
    </Link>
  )
  if (!onSelect) return tile
  return (
    <div className="tile-wrap">
      {tile}
      <label className="tile-check" title={t('btSelect', d.title)}>
        <input type="checkbox" checked={!!selected} aria-label={t('btSelect', d.title)}
          onClick={e => onSelect(e.shiftKey)}
          onKeyDown={e => { if (e.key === ' ' || e.key === 'Enter') { e.preventDefault(); onSelect(e.shiftKey) } }} onChange={() => undefined} />
      </label>
    </div>
  )
}
