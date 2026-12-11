import { Link } from 'react-router-dom'
import { originalUrl, thumbUrl, type DocSummary } from '../api'
import { dragOut, fmtDate, tagLabel } from '../lib/docs'
import { fmtAmount } from '../lib/format'

/** A document in a grid: preview, title, partner, date, amount, tags. */
export function DocTile({ d }: { d: DocSummary }) {
  return (
    <Link to={`/documents/${d.id}`} className="tile" onDragStart={e => dragOut(e, originalUrl(d.id), `${d.title}.pdf`)}>
      <div className="thumb"><img src={thumbUrl(d.id)} alt="" loading="lazy" onError={e => { (e.target as HTMLImageElement).style.visibility = 'hidden' }} /></div>
      <div className="meta">
        <div className="t" title={d.title}>{d.title}</div>
        <div className="small muted">{[d.correspondent, fmtDate(d.doc_date), fmtAmount(d.amount, d.currency)].filter(Boolean).join(' · ') || fmtDate(d.created_at)}</div>
        <div className="dots">{d.tags.map(x => <span key={x.id} className="chip mini" style={{ ['--c' as string]: x.color }}><i className="dot" />{tagLabel(x)}</span>)}</div>
        {d.snippet && <div className="snippet">{d.snippet}</div>}
      </div>
    </Link>
  )
}
