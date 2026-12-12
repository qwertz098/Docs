// Accounts: bookings with payment proposals (confirm or reject), linking a booking to a document by hand, SEPA
// transfer files for open invoices, the account form, the statement import and the bank code list. Docs never talks
// to a bank. The page around them is Contracts & accounts (Contracts.tsx); bank codes live in Settings.
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, ApiError, type DocSummary } from '../api'
import { GiroCode, QrBill } from './Payment'
import { CsvMapping, type CsvMap, type CsvPreview } from './CsvMapping'
import { confirmDialog } from '../components/Dialog'
import { Load } from '../components/Load'
import { changed } from '../lib/events'
import { http, saveBlob, filenameOf, send } from '../lib/http'
import { fmtDate } from '../lib/docs'
import { editAmount, fmtAmount, parseAmount } from '../lib/format'
import { useBusy, useLoad } from '../lib/hooks'
import { toast, toastError } from '../lib/toast'
import { t, type Key } from '../i18n'

export type Account = { id: string; name: string; iban: string; bic?: string | null; holder?: string | null; currency: string; balance?: number | null; balance_date?: string | null; bookings: number; unlinked: number; proposals: number; bank?: { name: string; place?: string | null; bic?: string | null } | null; csv_mapping?: CsvMap | null }
type LinkRow = { id: string; state: string; score: number; reasons: string[]; document_id: string; title: string; amount?: number | null; currency?: string }
type Booking = { id: string; booking_date: string; amount: number; currency: string; name?: string | null; iban?: string | null; purpose?: string | null; status: string; links: LinkRow[] }
type Candidate = { document_id: string; title: string; name: string; iban?: string | null; bic?: string | null; amount?: number | null; currency: string; purpose: string; due_date?: string | null; prepared?: string | null; girocode: boolean; qrbill: boolean;
  report?: { ok: boolean; problem?: string | null; bank?: { name: string } | null; known_names: string[]; warnings: string[] } | null }
type Batch = { id: string; filename: string; total: number; count: number; execution_date: string; created_at: string }

function LinkPicker({ booking, onDone }: { booking: Booking; onDone: () => void }) {
  const [q, setQ] = useState(booking.name ?? '')
  const [hits, setHits] = useState<DocSummary[]>([])
  const [busy, run] = useBusy()
  useEffect(() => { const id = setTimeout(() => { if (q.trim()) api.list({ q, limit: 8 }).then(r => setHits(r.items)).catch(toastError); else setHits([]) }, 250); return () => clearTimeout(id) }, [q])
  return (
    <div className="col" style={{ gap: 6 }}>
      <input className="field" autoFocus value={q} onChange={e => setQ(e.target.value)} placeholder={t('bankFindDoc')} aria-label={t('bankFindDoc')} />
      {hits.map(d => (
        <button key={d.id} className="btn ghost" disabled={busy} style={{ justifyContent: 'space-between' }} onClick={() => run(async () => { await http.post(`/bookings/${booking.id}/link`, { document_id: d.id }); onDone(); changed('docs') }, t('saved'))}>
          <span>{d.title}</span><span className="muted small">{fmtDate(d.doc_date)} {fmtAmount(d.amount, d.currency)}</span>
        </button>
      ))}
    </div>
  )
}

export function Bookings({ acc, reload }: { acc: Account; reload: () => void }) {
  const [filter, setFilter] = useState(acc.proposals ? 'proposed' : 'all')
  const [q, setQ] = useState('')
  const [picking, setPicking] = useState<string | null>(null)
  const rows = useLoad(async () => (await http.get<{ items: Booking[] }>(`/accounts/${acc.id}/bookings`, { filter, q })).items, [filter, q, acc.id, acc.bookings])
  const [busy, run] = useBusy()
  const decide = (id: string, accept: boolean) => run(async () => { await http.post(`/payments/${id}/decide`, { accept }); toast(accept ? t('bankPaidToast') : t('rejected')); rows.reload(); reload(); changed('docs', 'counts') })
  const filters: [string, Key][] = [['proposed', 'bankProposals'], ['unlinked', 'bankUnlinked'], ['out', 'bankOut'], ['in', 'bankIn'], ['all', 'all']]
  return (
    <div className="col" style={{ gap: 10 }}>
      <div className="row">
        {filters.map(([k, label]) => <button key={k} className={`btn ${filter === k ? 'primary' : 'ghost'}`} aria-pressed={filter === k} onClick={() => setFilter(k)}>{t(label)}{k === 'proposed' && acc.proposals ? ` ${acc.proposals}` : k === 'unlinked' ? ` ${acc.unlinked}` : ''}</button>)}
        <input className="field grow" style={{ minWidth: 160 }} type="search" value={q} onChange={e => setQ(e.target.value)} placeholder={t('bankSearch')} aria-label={t('bankSearch')} />
      </div>
      <Load state={rows} empty={t('empty')}>{list => list.map(b => (
        <div key={b.id} className="card col booking" style={{ opacity: b.status === 'ignored' ? 0.6 : 1 }}>
          <div className="row" style={{ flexWrap: 'nowrap' }}>
            <span className="mono small muted" style={{ width: 86, flex: 'none' }}>{fmtDate(b.booking_date)}</span>
            <b className="grow ellipsis">{b.name || '—'}</b>
            <span className={`mono ${b.amount < 0 ? '' : 'ok'}`} style={{ fontWeight: 600 }}>{fmtAmount(b.amount, b.currency)}</span>
          </div>
          {b.purpose && <div className="small muted">{b.purpose}</div>}
          {b.links.map(l => (
            <div key={l.id} className={`proposal ${l.state === 'proposed' ? 'open' : ''}`}>
              <div className="row" style={{ gap: 8 }}>
                <span className="small muted">{l.state === 'proposed' ? t('bankProposal') : '✓'}</span>
                <Link to={`/documents/${l.document_id}`} className="grow" style={{ fontWeight: 600 }}>{l.title}</Link>
                {l.amount != null && <span className="small mono muted">{fmtAmount(l.amount, l.currency)}</span>}
                {l.state === 'proposed' && <>
                  <button className="btn sm primary" disabled={busy} onClick={() => decide(l.id, true)}>{t('confirm')}</button>
                  <button className="btn sm" disabled={busy} onClick={() => decide(l.id, false)}>{t('reject')}</button>
                </>}
              </div>
              {l.state === 'proposed' && <div className="reasons">{l.reasons.map(r => <span key={r} className="chip small">{r}</span>)}</div>}
            </div>
          ))}
          {b.status !== 'linked' && (
            <div className="row" style={{ gap: 6 }}>
              <button className="btn sm ghost" aria-expanded={picking === b.id} onClick={() => setPicking(picking === b.id ? null : b.id)}>🔗 {t('bankLinkDoc')}</button>
              <button className="btn sm ghost" disabled={busy} onClick={() => run(async () => { await http.post(`/bookings/${b.id}/ignore`); rows.reload(); reload() })}>{b.status === 'ignored' ? t('bankNeedsDoc') : t('bankNoDoc')}</button>
            </div>
          )}
          {picking === b.id && <LinkPicker booking={b} onDone={() => { setPicking(null); rows.reload(); reload() }} />}
        </div>
      ))}</Load>
    </div>
  )
}

/** The server marks transfers that need a second look (code needs_review, with the warnings). */
const needsReview = (e: unknown) => e instanceof ApiError && e.status === 409 && (e.code === 'needs_review' || e.body.needs_review === true)

export function Transfers({ accounts }: { accounts: Account[] }) {
  type Pick = Candidate & { on: boolean; amountText: string }
  const [pick, setPick] = useState<Record<string, Pick>>({})
  const [acc, setAcc] = useState(accounts[0]?.id ?? '')
  const [date, setDate] = useState(new Date(Date.now() + 86400000).toISOString().slice(0, 10))
  const [version, setVersion] = useState('09')
  const [qr, setQr] = useState<string | null>(null)
  const [busy, run] = useBusy()
  const data = useLoad(async () => {
    const [c, b] = await Promise.all([http.get<{ items: Candidate[] }>('/transfers/candidates'), http.get<{ items: Batch[] }>('/transfers')])
    setPick(Object.fromEntries(c.items.map(x => [x.document_id, { ...x, on: false, amountText: editAmount(x.amount) }])))
    return { cands: c.items, batches: b.items }
  }, [])
  useEffect(() => { if (!acc && accounts[0]) setAcc(accounts[0].id) }, [accounts, acc])
  const chosen = Object.values(pick).filter(x => x.on)
  const bad = chosen.filter(x => { const n = parseAmount(x.amountText); return n === null || Number.isNaN(n) })
  const total = chosen.reduce((s, x) => s + (parseAmount(x.amountText) || 0), 0)
  const create = async (accept = false): Promise<void> => {
    let again = false
    await run(async () => {
      try {
        const r = await http.post<{ id: string; filename: string; checked_with?: string[] }>('/transfers', { account_id: acc, execution_date: date, version, accept_warnings: accept,
          items: chosen.map(x => ({ document_id: x.document_id, name: x.name, iban: x.iban, bic: x.bic || null, amount: parseAmount(x.amountText), purpose: x.purpose })) })
        const file = await send('GET', `/transfers/${r.id}/file`)
        saveBlob(await file.blob(), filenameOf(file, r.filename))
        toast(`${r.filename} · ${t('painChecked', (r.checked_with ?? ['structure']).map(x => x === 'structure' ? t('painStructure') : x).join(', '))}`); data.reload(); changed('docs')
      } catch (e) {
        if (!accept && needsReview(e) && await confirmDialog(t('bankReviewTitle'), { text: `${(((e as ApiError).body.warnings as string[] | undefined)?.join('\n') || (e as Error).message)}\n\n${t('bankCreateAnyway')}`, ok: t('bankCreateFile') })) { again = true; return }
        throw e
      }
    })
    if (again) await create(true)
  }
  const set = (id: string, patch: Partial<Pick>) => setPick(p => ({ ...p, [id]: { ...p[id], ...patch } }))
  return (
    <div className="col" style={{ gap: 12 }}>
      <p className="small muted" style={{ margin: 0 }}>{t('bankTransferHint')}</p>
      <Load state={data}>{({ cands, batches }) => <>
        {cands.length === 0 && <p className="muted">{t('bankNoOpen')}</p>}
        {cands.map(c => {
          const x = pick[c.document_id]; if (!x) return null
          const rep = c.report
          const amountBad = Number.isNaN(parseAmount(x.amountText))
          const euro = c.currency === 'EUR'
          return (
            <div key={c.document_id} className="card col" style={{ gap: 8, padding: 12 }}>
              <div className="row">
                <input type="checkbox" checked={x.on} disabled={!rep?.ok || !euro} onChange={e => set(c.document_id, { on: e.target.checked })} aria-label={c.title} />
                <Link to={`/documents/${c.document_id}`} className="grow" style={{ fontWeight: 600 }}>{c.title}</Link>
                {c.due_date && <span className="small muted">{t('due')} {fmtDate(c.due_date)}</span>}
                {c.prepared && <span className="chip small">{t('bankPrepared')} {fmtDate(c.prepared)}</span>}
                {(c.girocode || c.qrbill) && <button className="btn ghost" aria-expanded={qr === c.document_id} onClick={() => setQr(qr === c.document_id ? null : c.document_id)} title={c.girocode ? t('bankQr') : t('bankQrBill')}>▦ QR</button>}
              </div>
              <div className="row">
                <input className="field" style={{ width: 220 }} value={x.name} onChange={e => set(c.document_id, { name: e.target.value })} aria-label={t('bankPayee')} placeholder={t('bankPayee')} />
                <input className="field mono" style={{ width: 250 }} value={x.iban ?? ''} onChange={e => set(c.document_id, { iban: e.target.value })} aria-label={t('iban')} placeholder={t('iban')} />
                <input className="field mono" style={{ width: 120 }} inputMode="decimal" value={x.amountText} aria-invalid={amountBad} onChange={e => set(c.document_id, { amountText: e.target.value })} aria-label={t('amount')} />
                <input className="field grow" style={{ minWidth: 160 }} value={x.purpose} onChange={e => set(c.document_id, { purpose: e.target.value })} aria-label={t('bankPurpose')} />
              </div>
              {amountBad && <div className="small warn">{t('amountInvalid', x.amountText)}</div>}
              {!euro && <div className="small muted">{t('bankNotEuro', c.currency)}</div>}
              {rep && <div className="small">{rep.ok ? <span className="ok">✓ {t('iban')} {rep.bank ? `· ${rep.bank.name}` : ''}{rep.known_names.length ? ` · ${t('bankKnownAs')} ${rep.known_names.join(', ')}` : ''}</span> : <span className="warn">✗ {rep.problem}</span>}</div>}
              {!rep && <div className="small warn">{t('bankNoIban')}</div>}
              {rep?.warnings.map(w => <div key={w} className="small warnbox">⚠ {w}</div>)}
              {qr === c.document_id && (c.girocode
                ? <GiroCode id={c.document_id} name={x.name} iban={x.iban ?? ''} amount={parseAmount(x.amountText) ?? undefined} purpose={x.purpose} />
                : <QrBill id={c.document_id} name={x.name} iban={x.iban ?? ''} amount={parseAmount(x.amountText) ?? undefined} currency={c.currency} message={x.purpose} />)}
            </div>
          )
        })}
        {cands.length > 0 && (
          <div className="card row" style={{ position: 'sticky', bottom: 0 }}>
            <select className="field" style={{ width: 230 }} value={acc} onChange={e => setAcc(e.target.value)} aria-label={t('bankFrom')}>
              {accounts.filter(a => (a.currency || 'EUR') === 'EUR').map(a => <option key={a.id} value={a.id}>{a.name} · {a.iban.slice(-6)}</option>)}
            </select>
            <label className="row small">{t('bankExecution')} <input className="field" type="date" style={{ width: 160 }} value={date} onChange={e => setDate(e.target.value)} /></label>
            <select className="field" style={{ width: 170 }} value={version} onChange={e => setVersion(e.target.value)} aria-label={t('bankFormat')}>
              <option value="09">pain.001.001.09</option><option value="03">pain.001.001.03 ({t('bankOlder')})</option>
            </select>
            <b className="grow" style={{ textAlign: 'right' }}>{chosen.length} · {fmtAmount(total, 'EUR')}</b>
            <button className="btn primary" disabled={busy || !chosen.length || !acc || bad.length > 0} onClick={() => create()}>⬇ {busy ? t('processing') : t('bankCreateFile')}</button>
          </div>
        )}
        {!accounts.length && cands.length > 0 && <p className="small warn">{t('bankNeedAccount')}</p>}
        {batches.length > 0 && (
          <div className="col">
            <h2>{t('bankFiles')}</h2>
            {batches.map(b => <div key={b.id} className="row small"><a href={`/api/v1/transfers/${b.id}/file`} className="mono grow">{b.filename}</a><span>{b.count} · {fmtAmount(b.total, 'EUR')} · {fmtDate(b.execution_date)}</span></div>)}
          </div>
        )}
      </>}</Load>
    </div>
  )
}

const CURRENCIES = ['EUR', 'CHF', 'GBP', 'USD', 'SEK', 'NOK', 'DKK', 'PLN', 'CZK', 'HUF', 'RON', 'ISK', 'JPY', 'CNY', 'CAD', 'AUD']

/** A new account (one's own IBAN): statements are imported into it. */
export function AccountForm({ onDone, onCancel }: { onDone: () => void; onCancel?: () => void }) {
  const [nu, setNu] = useState({ name: '', iban: '', holder: '', currency: 'EUR' })
  const [busy, run] = useBusy()
  return (
    <form className="card col" style={{ gap: 6, maxWidth: 420 }} onSubmit={e => { e.preventDefault(); run(async () => { await http.post('/accounts', nu); setNu({ name: '', iban: '', holder: '', currency: 'EUR' }); onDone() }, t('saved')) }}>
      <input className="field" autoFocus value={nu.name} onChange={e => setNu({ ...nu, name: e.target.value })} placeholder={t('bankAccountName')} aria-label={t('name')} />
      <input className="field mono" value={nu.iban} onChange={e => setNu({ ...nu, iban: e.target.value })} placeholder={t('iban')} aria-label={t('iban')} />
      <input className="field" value={nu.holder} onChange={e => setNu({ ...nu, holder: e.target.value })} placeholder={t('bankHolder')} aria-label={t('bankHolder')} />
      <label className="f">{t('bankCurrency')}
        <input className="field mono" list="currencies" maxLength={3} style={{ width: 110 }} value={nu.currency} onChange={e => setNu({ ...nu, currency: e.target.value.toUpperCase() })} />
        <datalist id="currencies">{CURRENCIES.map(c => <option key={c} value={c} />)}</datalist>
      </label>
      <div className="row"><button className="btn sm primary" disabled={busy || !nu.name || !nu.iban || nu.currency.length !== 3}>{t('create')}</button>{onCancel && <button type="button" className="btn sm ghost" onClick={onCancel}>{t('back')}</button>}</div>
    </form>
  )
}

/** Import a statement file (CAMT, MT940, CSV) into an account. A CSV whose layout Docs does not know asks for the
 * columns once (CsvMapping); they are remembered for the account. */
export function StatementImport({ acc, onDone }: { acc: Account; onDone: () => void }) {
  const [busy, run] = useBusy()
  const [mapping, setMapping] = useState<{ file: File; preview?: CsvPreview | null } | null>(null)
  const done = (j: { new: number; duplicates: number; proposals: number }) => { setMapping(null); toast(t('bankImported', j.new, j.duplicates, j.proposals)); onDone(); changed('docs', 'counts') }
  const upload = (file: File) => run(async () => {
    const form = new FormData(); form.append('file', file, file.name)
    try {
      done(await http.form<{ new: number; duplicates: number; proposals: number }>(`/accounts/${acc.id}/import`, form))
    } catch (e) {
      if (e instanceof ApiError && (e.code === 'csv_mapping_needed' || (e.code === 'statement_unreadable' && e.body.csv === true))) {
        if (e.code === 'statement_unreadable') toastError(e)
        setMapping({ file, preview: (e.body.preview as CsvPreview | undefined) ?? null })
        return
      }
      throw e
    }
  })
  const forget = () => run(async () => { await http.post(`/accounts/${acc.id}/csv-mapping`, { mapping: null }); onDone() }, t('saved'))
  return <>
    <label className="btn sm primary" title={t('bankImportHint')} aria-disabled={busy}>⬆ {busy ? t('processing') : t('bankImport')}
      <input type="file" className="sr-only" disabled={busy} accept=".xml,.sta,.mt940,.940,.csv,.txt,.tsv" onChange={e => { const f = e.target.files?.[0]; if (f) upload(f); e.target.value = '' }} />
    </label>
    {acc.csv_mapping && !mapping && <button className="btn sm ghost" disabled={busy} title={t('bankCsvRemembered')} onClick={forget}>{t('bankCsvForget')}</button>}
    {mapping && <CsvMapping accountId={acc.id} file={mapping.file} first={mapping.preview} currency={acc.currency || 'EUR'} onImported={done} onCancel={() => setMapping(null)} />}
  </>
}

/** Administration › Bank codes: IBANs of all IBAN countries are checked with the built-in directory; for German IBANs
 * the Bundesbank bank code file (optional) wins and adds the place. */
export function BankCodes() {
  const state = useLoad(async () => {
    const [a, d] = await Promise.all([http.get<{ blz_list: boolean }>('/accounts'),
      http.get<{ iban_countries: string[]; bank_countries: string[]; national_check: string[]; source?: string | null }>('/banking/directory')])
    return { ...a, dir: d }
  }, [])
  const [busy, run] = useBusy()
  const upload = (f: File) => run(async () => {
    const fd = new FormData(); fd.append('file', f, f.name)
    const j = await http.form<{ banks: number }>('/banking/blz', fd)
    toast(t('bankCodesLoaded', j.banks)); state.reload()
  })
  return (
    <section className="col" style={{ gap: 12, maxWidth: 780 }}>
      <h2>{t('bankDirectory')}</h2>
      <Load state={state}>{s => <>
        <p className="small" style={{ margin: 0 }}>{t('bankDirectoryHint', s.dir.iban_countries.length, s.dir.national_check.join(', '), s.dir.bank_countries.length)}</p>
        <p className="small muted mono" style={{ margin: 0 }}>{s.dir.bank_countries.join(' ')}</p>
        {s.dir.source && <p className="small muted" style={{ margin: 0 }}>{s.dir.source}</p>}
        <h2>{t('bankCodes')}</h2>
        <p className="small muted" style={{ margin: 0 }}>{t('bankBlzHint')}</p>
        <div className="small">{s.blz_list ? `✓ ${t('bankCodesPresent')}` : t('bankCodesMissing')}</div>
      </>}</Load>
      <div className="row">
        <label className="btn primary" aria-disabled={busy}>⬆ {busy ? t('processing') : t('bankCodesUpload')}
          <input type="file" className="sr-only" accept=".txt" disabled={busy} onChange={e => { const f = e.target.files?.[0]; if (f) upload(f); e.target.value = '' }} />
        </label>
      </div>
      <PainSchemas />
    </section>
  )
}

const LINK_KEYS: Record<string, Key> = { iso: 'painLinkIso', 'iso-archive': 'painLinkIsoArchive', 'epc-sct': 'painLinkEpcSct', 'epc-inst': 'painLinkEpcInst', dk: 'painLinkDk' }
type Schemas = { folder: string; files: { name: string; version?: string | null; applies: string; ok: boolean; error?: string | null }[]; links: { id: string; label: string; url: string }[] }

/** The official pain.001 schemas are not shipped (licence); administrators put them into DOCS_PAIN_XSD_DIR. */
function PainSchemas() {
  const state = useLoad(() => http.get<Schemas>('/transfers/schemas'), [])
  return (
    <div className="col" style={{ gap: 8 }}>
      <h2>{t('painSchemas')}</h2>
      <p className="small muted" style={{ margin: 0 }}>{t('painSchemasHint')}</p>
      <Load state={state}>{d => <>
        <div className="small">{t('painSchemasFolder')} <code className="break">{d.folder}</code></div>
        {d.files.length === 0 && <div className="small muted">{t('painSchemasNone')}</div>}
        {d.files.map(f => <div key={f.name} className={`small ${f.ok ? '' : 'warn-text'}`}>{f.ok ? '✓' : '⚠'} <code>{f.name}</code>{f.version ? ` · pain.001.001.${f.version}` : ''}{f.applies !== 'all' ? ` · ${t(f.applies === 'instant' ? 'painSchemasInstant' : 'painSchemasNotInstant')}` : ''}{f.error ? ` · ${f.error}` : ''}</div>)}
        <b className="small">{t('painSchemasWhere')}</b>
        <ul className="small" style={{ margin: 0, paddingLeft: 18 }}>
          {d.links.map(l => <li key={l.id}><a href={l.url} target="_blank" rel="noreferrer">{LINK_KEYS[l.id] ? t(LINK_KEYS[l.id]) : l.label}</a></li>)}
        </ul>
      </>}</Load>
    </div>
  )
}
