// Hand-made charts of the statistics page (no chart library): a time chart (lines, or columns that may go below zero)
// with a crosshair, a tooltip and the keyboard (arrows choose a period, Enter opens its list), ranked bars, a thin
// segmented bar, a meter and the card that switches each chart to a table ("As table"). Colours are the scheme's tokens
// (styles.css › Statistics): --series-1/2 validated for every wb-themes surface, text always in --fg/--muted.
import { useId, useState, type ReactNode } from 'react'
import { Link } from 'react-router-dom'
import { t } from '../i18n'
import { useWidth } from '../lib/stats'

/** A card with a chart and its table twin; the choice is per card. `note` explains how it counts. */
export function ChartCard({ title, note, table, children, className = '' }: { title: string; note?: ReactNode; table: ReactNode; children: ReactNode; className?: string }) {
  const [asTable, setAsTable] = useState(false)
  const id = useId()
  return (
    <section className={`card chart-card ${className}`} aria-labelledby={id}>
      <div className="chart-head">
        <h2 id={id}>{title}</h2>
        <button type="button" className="btn sm" aria-pressed={asTable} onClick={() => setAsTable(!asTable)}>{asTable ? t('sxAsChart') : t('sxAsTable')}</button>
      </div>
      {note && <p className="small muted chart-note">{note}</p>}
      {asTable ? <div className="chart-table">{table}</div> : children}
    </section>
  )
}

export type Series = { key: string; name: string; values: number[]; cls: string }

const niceStep = (span: number, ticks: number) => {
  const raw = span / Math.max(1, ticks)
  const mag = 10 ** Math.floor(Math.log10(raw || 1))
  const n = raw / mag
  return (n <= 1 ? 1 : n <= 2 ? 2 : n <= 2.5 ? 2.5 : n <= 5 ? 5 : 10) * mag
}

/** Y range and ticks: clean numbers, always through zero. */
function yScale(values: number[]): { lo: number; hi: number; ticks: number[] } {
  const max = Math.max(0, ...values), min = Math.min(0, ...values)
  if (max === min) return { lo: 0, hi: 1, ticks: [0, 1] }
  const step = niceStep(max - min, 3)
  const lo = Math.floor(min / step) * step, hi = Math.ceil(max / step) * step
  const ticks: number[] = []
  for (let v = lo; v <= hi + step / 2; v += step) ticks.push(Math.round(v * 1e6) / 1e6)
  return { lo, hi, ticks }
}

/** A column's path: square at the baseline, 4 px rounded at the data end (up or down). */
function columnPath(x: number, w: number, base: number, end: number): string {
  const h = Math.abs(end - base)
  const r = Math.min(4, w / 2, h)
  if (h < 0.5) return ''
  if (end < base) return `M${x},${base}V${end + r}Q${x},${end} ${x + r},${end}H${x + w - r}Q${x + w},${end} ${x + w},${end + r}V${base}Z`
  return `M${x},${base}V${end - r}Q${x},${end} ${x + r},${end}H${x + w - r}Q${x + w},${end} ${x + w},${end - r}V${base}Z`
}

/** Periods along X, lines (several series) or columns (one series, may be negative). Hover or the arrow keys show a
 * period's values; a click or Enter opens its document list (`onOpen`). The table twin is the parent's. */
export function TimeChart({ title, labels, long, tick, series, kind, fmt, onOpen, height = 200 }: {
  title: string; labels: string[]; long: (i: number) => string; tick: (i: number) => string | null; series: Series[]; kind: 'line' | 'column'
  fmt: (v: number) => string; onOpen?: (i: number) => void; height?: number
}) {
  const [box, width] = useWidth<HTMLDivElement>()
  const [at, setAt] = useState<number | null>(null)
  const id = useId()
  const n = labels.length
  const all = series.flatMap(s => s.values)
  const ys = yScale(all)
  const tickW = Math.max(...ys.ticks.map(v => fmt(v).length)) * 7 + 8
  const left = Math.min(70, Math.max(28, tickW)), right = kind === 'line' ? 40 : 8, top = 10, bottom = 24
  const w = Math.max(width, 160), plotW = Math.max(10, w - left - right), plotH = height - top - bottom
  const x = (i: number) => left + (kind === 'line' ? (n <= 1 ? plotW / 2 : (i / (n - 1)) * plotW) : ((i + 0.5) / n) * plotW)
  const y = (v: number) => top + plotH - ((v - ys.lo) / (ys.hi - ys.lo)) * plotH
  const slot = plotW / Math.max(1, n)
  const bw = Math.max(2, Math.min(24, slot - 2))
  const every = Math.max(1, Math.ceil(n / Math.max(1, Math.floor(plotW / 46))))
  const indexAt = (clientX: number): number | null => {
    const r = box.current?.getBoundingClientRect()
    if (!r || !n) return null
    const px = clientX - r.left - left
    const i = kind === 'line' ? Math.round((px / plotW) * (n - 1)) : Math.floor(px / slot)
    return Math.max(0, Math.min(n - 1, i))
  }
  const key = (e: React.KeyboardEvent) => {
    if (!n) return
    if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') {
      e.preventDefault()
      setAt(a => Math.max(0, Math.min(n - 1, (a ?? (e.key === 'ArrowRight' ? -1 : n)) + (e.key === 'ArrowRight' ? 1 : -1))))
    } else if (e.key === 'Home' || e.key === 'End') { e.preventDefault(); setAt(e.key === 'Home' ? 0 : n - 1) }
    else if (e.key === 'Enter' && at !== null && onOpen) { e.preventDefault(); onOpen(at) }
    else if (e.key === 'Escape') setAt(null)
  }
  // end values only where they stand apart; converging lines leave them to the legend and the tooltip
  const ends = kind === 'line' && n > 0 ? series.map(s => y(s.values[n - 1])) : []
  const endLabels = ends.every((a, i) => ends.every((b, j) => i === j || Math.abs(a - b) >= 14))
  const tipLeft = at === null ? 0 : Math.min(Math.max(x(at) - 80, 0), w - 170)
  return (
    <div className="chart" ref={box}>
      {series.length > 1 && (
        <ul className="legend" aria-hidden="true">
          {series.map(s => <li key={s.key}><i className={`key line ${s.cls}`} />{s.name}</li>)}
        </ul>
      )}
      <div className="plot" tabIndex={0} role="group" aria-roledescription={t('sxChartRole')} aria-label={`${title}. ${t('sxChartKeys')}`}
        aria-describedby={at !== null ? `${id}-tip` : undefined}
        onPointerMove={e => setAt(indexAt(e.clientX))} onPointerLeave={() => setAt(null)} onKeyDown={key} onBlur={() => setAt(null)}
        onClick={e => { const i = indexAt(e.clientX); if (i !== null && onOpen) onOpen(i) }}
        style={{ cursor: onOpen ? 'pointer' : undefined }}>
        <svg width={w} height={height} viewBox={`0 0 ${w} ${height}`} role="img" aria-labelledby={`${id}-t`}>
          <title id={`${id}-t`}>{title}</title>
          {ys.ticks.map(v => (
            <g key={v}>
              <line className={v === 0 ? 'axis' : 'grid'} x1={left} x2={left + plotW} y1={Math.round(y(v)) + 0.5} y2={Math.round(y(v)) + 0.5} />
              <text className="tick" x={left - 6} y={y(v) + 4} textAnchor="end">{fmt(v)}</text>
            </g>
          ))}
          {labels.map((_, i) => {
            const s = i % every === 0 ? tick(i) : null
            return s ? <text key={i} className="tick" x={x(i)} y={height - 6} textAnchor="middle">{s}</text> : null
          })}
          {kind === 'column' && series[0]?.values.map((v, i) => (
            <path key={i} className={`col ${series[0].cls} ${at === i ? 'on' : ''}`} d={columnPath(x(i) - bw / 2, bw, y(0), y(v))} />
          ))}
          {kind === 'line' && at !== null && <line className="cross" x1={x(at)} x2={x(at)} y1={top} y2={top + plotH} />}
          {kind === 'line' && series.map(s => (
            <g key={s.key}>
              <path className={`ln ${s.cls}`} d={s.values.map((v, i) => `${i ? 'L' : 'M'}${x(i).toFixed(1)},${y(v).toFixed(1)}`).join('')} />
              {n > 0 && <>
                <circle className={`dot ${s.cls}`} cx={x(n - 1)} cy={y(s.values[n - 1])} r={4} />
                {endLabels && <text className="endval" x={x(n - 1) + 8} y={y(s.values[n - 1]) + 4}>{fmt(s.values[n - 1])}</text>}
              </>}
              {at !== null && <circle className={`dot ${s.cls}`} cx={x(at)} cy={y(s.values[at])} r={4} />}
            </g>
          ))}
        </svg>
        {at !== null && (
          <div className="chart-tip" id={`${id}-tip`} role="status" style={{ left: tipLeft }}>
            <div className="small muted">{long(at)}</div>
            {series.map(s => <div key={s.key}><i className={`key line ${s.cls}`} /><b>{fmt(s.values[at])}</b> <span className="muted">{s.name}</span></div>)}
            {onOpen && <div className="small muted">{t('sxOpenHint')}</div>}
          </div>
        )}
      </div>
    </div>
  )
}

export type BarRow = { key: string; label: string; value: number; to: string; note?: string; color?: string; type?: string | null }

/** Ranked horizontal bars; each row is a link to its document list. One series: one colour (or a tag's or type's
 * colour with more colour switched on). The number stands at the bar's end. */
export function BarList({ rows, fmt = String, label }: { rows: BarRow[]; fmt?: (v: number) => string; label: string }) {
  const max = Math.max(1, ...rows.map(r => r.value))
  return (
    <ul className="bars" aria-label={label}>
      {rows.map(r => (
        <li key={r.key} data-type={r.type ?? undefined} style={r.color ? { ['--c' as string]: r.color } : undefined}>
          <Link to={r.to} className={`bar-row ${r.color ? 'tagged' : ''}`} aria-label={`${r.label}: ${fmt(r.value)}${r.note ? ` (${r.note})` : ''}`}>
            <span className="bar-label" title={r.note ? `${r.label} – ${r.note}` : r.label}>{r.color && <i className="dot" />}<span className="ellipsis">{r.label}</span></span>
            <span className="bar-track"><span className="bar-fill" style={{ width: `${Math.max(1, (r.value / max) * 100)}%` }} /></span>
            <span className="bar-value">{fmt(r.value)}</span>
          </Link>
        </li>
      ))}
    </ul>
  )
}

/** One whole in parts, thin (8 px), ordered (stack age): the parts in steps of one hue; names and numbers in the legend. */
export function SegBar({ parts, label }: { parts: { key: string; label: string; value: number; to?: string }[]; label: string }) {
  const total = parts.reduce((a, p) => a + p.value, 0)
  return (
    <div className="seg-chart" role="img" aria-label={`${label}: ${parts.map(p => `${p.label} ${p.value}`).join(', ')}`}>
      <div className="seg-bar">
        {total > 0 && parts.filter(p => p.value > 0).map(p => <span key={p.key} className={`seg-part s-${p.key}`} style={{ flexGrow: p.value }} />)}
      </div>
      <ul className="seg-legend">
        {parts.map(p => (
          <li key={p.key}><i className={`key box s-${p.key}`} />{p.to && p.value ? <Link to={p.to}>{p.label}</Link> : p.label} <b>{p.value}</b></li>
        ))}
      </ul>
    </div>
  )
}

/** A share 0…1 as a meter: the fill on a lighter track of the same hue. */
export function Meter({ value, label }: { value: number; label: string }) {
  return (
    <div className="meter" role="meter" aria-valuemin={0} aria-valuemax={100} aria-valuenow={Math.round(value * 100)} aria-label={label}>
      <span style={{ width: `${Math.max(0, Math.min(1, value)) * 100}%` }} />
    </div>
  )
}
