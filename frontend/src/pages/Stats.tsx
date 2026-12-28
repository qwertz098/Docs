// Statistics (owner 2026-12-28: „Mir gefällt auch das Statistik-Dashboard.“): numbers and charts of the documents the
// person may read (stats.overview), for one space or all and a range of years. Every tile, bar and period opens the
// document list with the same filters; every chart has its table ("As table"). The range and the space are in the URL.
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { api, type Stats } from '../api'
import { BarList, ChartCard, Meter, SegBar, TimeChart, type BarRow } from '../components/Charts'
import { HelpLink } from '../components/HelpLink'
import { Load } from '../components/Load'
import { typeName } from '../lib/docs'
import { fmtAmount } from '../lib/format'
import { useLoad, usePageTitle } from '../lib/hooks'
import { useMe } from '../lib/session'
import { listLink, periodDays } from '../lib/stats'
import { fmtBytes, fmtNumber, getLang, t, tMaybe } from '../i18n'

const THIS_YEAR = new Date().getFullYear()
const iso = (d: Date) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
const inDays = (n: number) => { const d = new Date(); d.setDate(d.getDate() + n); return iso(d) }

const monthOf = (period: string, style: 'short' | 'long') => {
  const [y, m] = period.split('-').map(Number)
  return new Date(y, m - 1, 15).toLocaleDateString(getLang(), style === 'long' ? { month: 'long', year: 'numeric' } : { month: 'short' })
}
const periodLong = (p: string) => (p.length === 4 ? p : monthOf(p, 'long'))
const periodTick = (p: string) => (p.length === 4 ? p : p.endsWith('-01') ? p.slice(0, 4) : monthOf(p, 'short'))
/** Compact numbers on axes (1.2K) – in full under 10,000. */
const axisNum = (v: number) => (Math.abs(v) < 10000 ? fmtNumber(v) : v.toLocaleString(getLang(), { notation: 'compact', maximumFractionDigits: 1 }))
const axisMoney = (cur: string) => (v: number) => {
  try { return v.toLocaleString(getLang(), { style: 'currency', currency: cur, notation: 'compact', maximumFractionDigits: 1 }) } catch { return axisNum(v) }
}
const pct = (v: number) => v.toLocaleString(getLang(), { style: 'percent', maximumFractionDigits: 0 })

const TEXT_SOURCES = ['textlayer', 'ocr', 'ai_ocr', 'mixed', 'einvoice', 'docx', 'office', 'text', 'external', 'none']
const AGES = ['week', 'month', 'quarter', 'older'] as const

export function StatsPage() {
  usePageTitle(t('stNav'))
  const me = useMe()
  const [params, setParams] = useSearchParams()
  const space = params.get('space') || undefined
  const allYears = params.get('years') === 'all'
  const yFrom = allYears ? undefined : Number(params.get('from')) || THIS_YEAR - 1
  const yTo = allYears ? undefined : Number(params.get('to')) || THIS_YEAR
  const state = useLoad(() => api.stats({ space_id: space, year_from: yFrom, year_to: yTo }), [space, yFrom, yTo], ['docs'])
  const set = (k: string, v: string | null) => setParams(p => {
    const q = new URLSearchParams(p)
    if (v === null) q.delete(k); else q.set(k, v)
    if (k === 'from' || k === 'to') q.delete('years')
    return q
  }, { replace: true })
  const spaces = (me?.spaces ?? []).filter(s => s.kind !== 'inbox')
  const years = state.data?.years ?? [THIS_YEAR - 1, THIS_YEAR]
  const yearOptions = [...new Set([...years, yFrom ?? THIS_YEAR, yTo ?? THIS_YEAR])].sort((a, b) => b - a)
  return (
    <section className="stats-page col" style={{ gap: 16 }}>
      <div className="page-head"><h1>{t('stNav')}</h1><HelpLink topic="stats" /></div>
      <div className="stats-filters row" role="group" aria-label={t('sxFilters')}>
        {spaces.length > 1 && (
          <label className="row small">{t('sxSpace')}
            <select className="field" value={space ?? ''} onChange={e => set('space', e.target.value || null)} data-testid="stats-space">
              <option value="">{t('sxAllSpaces')}</option>
              {spaces.map(s => <option key={s.id} value={s.id}>{s.name}</option>)}
            </select>
          </label>
        )}
        <label className="row small">{t('sxFrom')}
          <select className="field" value={allYears ? '' : String(yFrom)} onChange={e => { set('from', e.target.value); if (yTo && Number(e.target.value) > yTo) set('to', e.target.value) }} data-testid="stats-from">
            {allYears && <option value="">{t('sxAllYears')}</option>}
            {yearOptions.map(y => <option key={y} value={y}>{y}</option>)}
          </select>
        </label>
        <label className="row small">{t('sxTo')}
          <select className="field" value={allYears ? '' : String(yTo)} onChange={e => { set('to', e.target.value); if (yFrom && Number(e.target.value) < yFrom) set('from', e.target.value) }} data-testid="stats-to">
            {allYears && <option value="">{t('sxAllYears')}</option>}
            {yearOptions.map(y => <option key={y} value={y}>{y}</option>)}
          </select>
        </label>
        <button type="button" className="btn sm" aria-pressed={allYears} onClick={() => setParams(p => { const q = new URLSearchParams(p); q.delete('from'); q.delete('to'); if (allYears) q.delete('years'); else q.set('years', 'all'); return q }, { replace: true })}>{t('sxAllYears')}</button>
      </div>
      <div className={state.loading && state.data ? 'stats-body refetch' : 'stats-body'}>
        <Load state={state}>{st => <Body st={st} space={space} ranged={!allYears} />}</Load>
      </div>
    </section>
  )
}

function Body({ st, space, ranged }: { st: Stats; space?: string; ranged: boolean }) {
  const nav = useNavigate()
  // the filters every link of the page carries: the space, and the range of years as document dates
  const scope: Record<string, unknown> = { space_id: space }
  const dated = ranged ? { date_from: `${st.year_from}-01-01`, date_to: `${st.year_to}-12-31` } : {}
  const link = (q: Record<string, unknown>, withRange = true) => listLink({ ...scope, ...(withRange ? dated : {}), ...q })
  const periods = st.per_period.map(x => x.period)
  const perTitle = st.period === 'month' ? t('sxPerMonth') : t('sxPerYear')
  const openDated = (i: number) => { const [a, b] = periodDays(periods[i]); nav(link({ date_from: a, date_to: b }, false)) }
  const typeRows: BarRow[] = st.types.map(x => ({ key: x.id, label: typeName(x.code, x.name), value: x.count, to: link({ doc_types: [x.code ?? x.name] }), type: x.code }))
  const corrRows: BarRow[] = st.correspondents.map(x => ({ key: x.id, label: x.name, value: x.count, to: link({ correspondents: [x.name] }) }))
  const tagRows: BarRow[] = st.tags.map(x => ({ key: x.id, label: x.path, value: x.count, to: link({ tags: [x.name] }), color: x.color,
    note: x.below ? t('sxTagOwn', x.own, x.below) : undefined }))
  const textTotal = Object.values(st.text_sources).reduce((a, b) => a + b, 0)
  if (!st.storage.documents) return <p className="muted">{t('sxEmpty')}</p>
  return (
    <div className="stats-grid">
      <div className="stat-tiles">
        <Tile tone="accent" label={t('documents')} value={fmtNumber(st.total)} to={link({})}
          sub={st.undated && !ranged ? t('sxUndated', st.undated) : ranged ? `${st.year_from}–${st.year_to}` : undefined} testid="tile-total" />
        <Tile tone="warn" label={t('sxNext30')} value={fmtNumber(st.due.next30)} to={link({ due_from: inDays(0), due_to: inDays(30), sort: 'due' }, false)}
          sub={t('sxNext90', st.due.next90)} testid="tile-due" />
        <Tile tone="bad" label={t('sxOverdue')} value={fmtNumber(st.due.overdue_unpaid)} to={link({ tags: ['unpaid'], due_to: inDays(-1), sort: 'due' }, false)} testid="tile-overdue" />
        <Tile tone="ok" label={t('stack')} value={fmtNumber(st.stack.size)} to={space ? link({ status: 'inbox' }, false) : '/'}
          sub={st.stack.oldest_days != null ? t('sxOldest', st.stack.oldest_days) : undefined} testid="tile-stack" />
        <Tile tone="violet" label={t('sxStorage')} value={fmtBytes(st.storage.bytes)} to={link({}, false)}
          sub={t('sxFiles', st.storage.files, st.storage.documents)} testid="tile-storage" />
      </div>

      <ChartCard className="wide" title={perTitle} note={t('sxPerNote')}
        table={<table className="data-table"><thead><tr><th scope="col">{t('sxPeriod')}</th><th scope="col" className="num">{t('sxAdded')}</th><th scope="col" className="num">{t('sxDated')}</th></tr></thead>
          <tbody>{st.per_period.map(x => { const [a, b] = periodDays(x.period); return (
            <tr key={x.period}><th scope="row">{periodLong(x.period)}</th>
              <td className="num"><Link to={link({ added_from: a, added_to: b }, false)}>{fmtNumber(x.added)}</Link></td>
              <td className="num"><Link to={link({ date_from: a, date_to: b }, false)}>{fmtNumber(x.dated)}</Link></td></tr>) })}</tbody></table>}>
        <TimeChart title={perTitle} kind="line" labels={periods} long={i => periodLong(periods[i])} tick={i => periodTick(periods[i])} fmt={axisNum}
          series={[{ key: 'dated', name: t('sxDated'), cls: 's1', values: st.per_period.map(x => x.dated) },
            { key: 'added', name: t('sxAdded'), cls: 's2', values: st.per_period.map(x => x.added) }]} onOpen={openDated} />
      </ChartCard>

      <ChartCard title={t('sxByType')} note={st.untyped ? t('sxUntyped', st.untyped) : undefined}
        table={<RowTable rows={typeRows} head={t('type')} />}>
        {typeRows.length ? <BarList rows={typeRows} label={t('sxByType')} fmt={fmtNumber} /> : <p className="muted small">{t('sxNone')}</p>}
      </ChartCard>

      <ChartCard title={t('sxCorrespondents')} note={st.no_correspondent ? t('sxNoCorrespondent', st.no_correspondent) : undefined}
        table={<RowTable rows={corrRows} head={t('correspondent')} />}>
        {corrRows.length ? <BarList rows={corrRows} label={t('sxCorrespondents')} fmt={fmtNumber} /> : <p className="muted small">{t('sxNone')}</p>}
      </ChartCard>

      <ChartCard title={t('sxTags')} note={t('sxTagsNote')} table={<RowTable rows={tagRows} head={t('tags')} />}>
        {tagRows.length ? <BarList rows={tagRows} label={t('sxTags')} fmt={fmtNumber} /> : <p className="muted small">{t('sxNone')}</p>}
      </ChartCard>

      {st.amounts.map(a => {
        const title = t('sxAmounts', a.currency)
        const money = (v: number) => fmtAmount(v, a.currency)
        return (
          <ChartCard key={a.currency} className="wide" title={title} note={t('sxAmountsNote')}
            table={<table className="data-table"><thead><tr><th scope="col">{t('sxPeriod')}</th><th scope="col" className="num">{t('sxTotal')}</th><th scope="col" className="num">{t('sxCredits')}</th><th scope="col" className="num">{t('sxCount')}</th></tr></thead>
              <tbody>{[...a.periods, ...(a.years.length > 1 && st.period === 'month' ? a.years : [])].map(x => { const [d0, d1] = periodDays(x.period); return (
                <tr key={x.period} className={x.period.length === 4 && st.period === 'month' ? 'sum' : undefined}><th scope="row">{periodLong(x.period)}</th>
                  <td className="num"><Link to={link({ currency: a.currency, date_from: d0, date_to: d1 }, false)}>{money(x.total)}</Link></td>
                  <td className="num">{x.credits ? money(x.credits) : '–'}</td><td className="num">{fmtNumber(x.count)}</td></tr>) })}
                <tr className="sum"><th scope="row">{t('sxTotal')}</th><td className="num"><Link to={link({ currency: a.currency })}>{money(a.total)}</Link></td><td /><td className="num">{fmtNumber(a.count)}</td></tr>
              </tbody></table>}>
            <div className="amount-head"><b className="big-num">{money(a.total)}</b> <span className="small muted">{t('sxAmountDocs', a.count)}</span></div>
            <TimeChart title={title} kind="column" labels={periods} long={i => periodLong(periods[i])} tick={i => periodTick(periods[i])} fmt={axisMoney(a.currency)}
              series={[{ key: 'total', name: t('sxTotal'), cls: 's1', values: a.periods.map(x => x.total) }]}
              onOpen={i => { const [d0, d1] = periodDays(periods[i]); nav(link({ currency: a.currency, date_from: d0, date_to: d1 }, false)) }} />
          </ChartCard>
        )
      })}

      <ChartCard title={t('stack')} note={t('sxNowNote')}
        table={<table className="data-table"><tbody>{AGES.map(k => <tr key={k}><th scope="row">{t(`sxAge_${k}`)}</th><td className="num">{fmtNumber(st.stack.ages[k])}</td></tr>)}</tbody></table>}>
        <SegBar label={t('sxStackAge')} parts={AGES.map(k => ({ key: k, label: t(`sxAge_${k}`), value: st.stack.ages[k] }))} />
      </ChartCard>

      <ChartCard title={t('sxRecognition')} note={t('sxRecognitionNote')}
        table={<table className="data-table"><tbody>
          <tr><th scope="row">{t('sxSuggested')}</th><td className="num">{fmtNumber(st.recognition.used)}</td></tr>
          <tr><th scope="row">{t('sxChanged')}</th><td className="num">{fmtNumber(st.recognition.corrected)}</td></tr>
          {TEXT_SOURCES.filter(k => st.text_sources[k]).map(k => <tr key={k}><th scope="row">{tMaybe(`ts_${k}`) ?? k}</th><td className="num">{fmtNumber(st.text_sources[k])}</td></tr>)}
        </tbody></table>}>
        {st.recognition.accepted_share != null ? <>
          <div className="amount-head"><b className="big-num">{pct(st.recognition.accepted_share)}</b> <span className="small muted">{t('sxAccepted', st.recognition.used, st.recognition.corrected)}</span></div>
          <Meter value={st.recognition.accepted_share} label={t('sxAcceptedShare')} />
          <p className="small"><Link to="/settings/learned">{t('rv3Learned')}</Link></p>
        </> : <p className="muted small">{t('sxNoSuggestions')}</p>}
        {textTotal > 0 && <>
          <h3 className="small muted">{t('sxTextFrom')}</h3>
          <ul className="text-sources">
            {TEXT_SOURCES.filter(k => st.text_sources[k]).map(k => <li key={k}><span>{tMaybe(`ts_${k}`) ?? k}</span><b>{fmtNumber(st.text_sources[k])}</b><span className="small muted">{pct(st.text_sources[k] / textTotal)}</span></li>)}
          </ul>
        </>}
      </ChartCard>
    </div>
  )
}

/** A stat tile: label, value, an optional line below; the whole tile opens the list. `tone` tints it with more colour. */
function Tile({ label, value, sub, to, tone, testid }: { label: string; value: string; sub?: string; to: string; tone: string; testid?: string }) {
  return (
    <Link to={to} className={`stat-tile tone-${tone}`} data-testid={testid}>
      <span className="stat-label">{label}</span>
      <span className="stat-value">{value}</span>
      {sub && <span className="small muted">{sub}</span>}
    </Link>
  )
}

function RowTable({ rows, head }: { rows: BarRow[]; head: string }) {
  if (!rows.length) return <p className="muted small">{t('sxNone')}</p>
  return (
    <table className="data-table">
      <thead><tr><th scope="col">{head}</th><th scope="col" className="num">{t('sxCount')}</th></tr></thead>
      <tbody>{rows.map(r => <tr key={r.key}><th scope="row"><Link to={r.to}>{r.label}</Link>{r.note && <span className="small muted"> · {r.note}</span>}</th><td className="num">{fmtNumber(r.value)}</td></tr>)}</tbody>
    </table>
  )
}
