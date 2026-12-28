import { Link } from 'react-router-dom'
import { originalUrl, thumbUrl, type DocSummary } from '../api'
import { dragOut, fmtDate, tagLabel } from '../lib/docs'
import { fmtAmount } from '../lib/format'
import { customText } from '../lib/custom'
import { t } from '../i18n'
import { Marked } from './Marked'

/** A document in a grid: preview, title, partner, date, amount, tags; with `onSelect` a tick box for batch editing
 * (Shift extends the selection from the last tick, also with the keyboard: Shift+Space). `q`: the search – its hits
 * are marked in title and snippet, and the document opens with them marked in its text. */
export function DocTile({ d, selected, onSelect, q }: { d: DocSummary; selected?: boolean; onSelect?: (range: boolean) => void; q?: string }) {
  const tile = (
    <Link to={`/documents/${d.id}${q?.trim() ? `?q=${encodeURIComponent(q.trim())}` : ''}`} className={`tile ${selected ? 'selected' : ''}`} data-doc={d.id} data-type={d.doc_type ?? undefined} onDragStart={e => dragOut(e, originalUrl(d.id), `${d.title}.pdf`)}>
      <div className="thumb"><img src={thumbUrl(d.id, d.rotation?.['1'] ?? 0)} alt="" loading="lazy" onError={e => { (e.target as HTMLImageElement).style.visibility = 'hidden' }} /></div>
      <div className="meta">
        <div className="t" title={d.title}><Marked text={d.title} q={q} /></div>
        <div className="small muted">{[d.correspondent, fmtDate(d.doc_date), fmtAmount(d.amount, d.currency)].filter(Boolean).join(' · ') || fmtDate(d.created_at)}</div>
        {(d.custom_fields?.length || d.asn_label) ? <div className="small muted cf-line ellipsis">
          {[d.asn_label, ...(d.custom_fields ?? []).slice(0, 3).map(c => `${c.name}: ${customText(c)}`)].filter(Boolean).join(' · ')}
        </div> : null}
        <div className="dots">{d.tags.map(x => <span key={x.id} className="chip mini" style={{ ['--c' as string]: x.color }}><i className="dot" />{tagLabel(x)}</span>)}</div>
        {d.snippet && <div className="snippet"><Marked text={d.snippet} q={q} /></div>}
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
