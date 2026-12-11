// Accounts: virtual accounts from statement files, bookings with payment proposals (confirm or reject), linking a
// booking to a document by hand, and SEPA transfer files for open invoices. Docs never talks to a bank.
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, type DocSummary } from '../api'
import { changed } from '../App'
import { t, type Key } from '../i18n'
import { fmtAmount, fmtDate, toast } from '../ui'
import { HelpLink } from './Help'
import { GiroCode } from './Payment'

export type Account = { id: string; name: string; iban: string; bic?: string | null; holder?: string | null; balance?: number | null; balance_date?: string | null; bookings: number; unlinked: number; proposals: number; bank?: { name: string; place: string; bic?: string } | null }
type LinkRow = { id: string; state: string; score: number; reasons: string[]; document_id: string; title: string; amount?: number | null }
type Booking = { id: string; booking_date: string; amount: number; currency: string; name?: string | null; iban?: string | null; purpose?: string | null; status: string; links: LinkRow[] }
type Candidate = { document_id: string; title: string; name: string; iban?: string | null; bic?: string | null; amount?: number | null; purpose: string; due_date?: string | null; prepared?: string | null;
  report?: { ok: boolean; problem?: string | null; bank?: { name: string } | null; known_names: string[]; warnings: string[] } | null }
type Batch = { id: string; filename: string; total: number; count: number; execution_date: string; created_at: string }

async function call<T>(method: string, path: string, body?: unknown): Promise<T> {
  const r = await fetch(`/api/v1${path}`, { method, headers: body ? { 'Content-Type': 'application/json' } : undefined, body: body ? JSON.stringify(body) : undefined })
  if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail ?? r.statusText)
  return r.json()
}
const err = (e: unknown) => toast(`${t('error')}: ${(e as Error).message}`)
const money = (n: number) => n.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })

function LinkPicker({ booking, onDone }: { booking: Booking; onDone: () => void }) {
  const [q, setQ] = useState(booking.name ?? '')
  const [hits, setHits] = useState<DocSummary[]>([])
  useEffect(() => { const id = setTimeout(async () => setHits(q.trim() ? (await api.list({ q, limit: 8 })).items : []), 250); return () => clearTimeout(id) }, [q])
  return (
    <div className="col" style={{ gap: 6 }}>
      <input className="field" autoFocus value={q} onChange={e => setQ(e.target.value)} placeholder={t('bankFindDoc')} aria-label={t('bankFindDoc')} />
      {hits.map(d => (
        <button key={d.id} className="btn ghost" style={{ justifyContent: 'space-between' }} onClick={async () => { try { await call('POST', `/bookings/${booking.id}/link`, { document_id: d.id }); toast(t('saved')); onDone(); changed() } catch (e) { err(e) } }}>
          <span>{d.title}</span><span className="muted small">{fmtDate(d.doc_date)} {fmtAmount(d.amount, d.currency)}</span>
        </button>
      ))}
    </div>
  )
}

export function Bookings({ acc, reload }: { acc: Account; reload: () => void }) {
  const [filter, setFilter] = useState(acc.proposals ? 'proposed' : 'all')
  const [q, setQ] = useState('')
  const [rows, setRows] = useState<Booking[]>([])
  const [picking, setPicking] = useState<string | null>(null)
  const load = async () => setRows((await call<{ items: Booking[] }>('GET', `/accounts/${acc.id}/bookings?filter=${filter}${q ? `&q=${encodeURIComponent(q)}` : ''}`)).items)
  useEffect(() => { load().catch(err) }, [filter, q, acc.id, acc.bookings])
  const decide = async (id: string, accept: boolean) => { try { await call('POST', `/payments/${id}/decide`, { accept }); toast(accept ? t('bankPaidToast') : t('reject')); load(); reload(); changed() } catch (e) { err(e) } }
  const filters: [string, Key][] = [['proposed', 'bankProposals'], ['unlinked', 'bankUnlinked'], ['out', 'bankOut'], ['in', 'bankIn'], ['all', 'all']]
  return (
    <div className="col" style={{ gap: 10 }}>
      <div className="row">
        {filters.map(([k, label]) => <button key={k} className={`btn ${filter === k ? 'primary' : 'ghost'}`} onClick={() => setFilter(k)}>{t(label)}{k === 'proposed' && acc.proposals ? ` ${acc.proposals}` : k === 'unlinked' ? ` ${acc.unlinked}` : ''}</button>)}
        <input className="field grow" style={{ minWidth: 160 }} type="search" value={q} onChange={e => setQ(e.target.value)} placeholder={t('bankSearch')} aria-label={t('bankSearch')} />
      </div>
      {rows.length === 0 && <p className="muted">{t('empty')}</p>}
      {rows.map(b => (
        <div key={b.id} className="card col booking" style={{ opacity: b.status === 'ignored' ? 0.6 : 1 }}>
          <div className="row" style={{ flexWrap: 'nowrap' }}>
            <span className="mono small muted" style={{ width: 86, flex: 'none' }}>{fmtDate(b.booking_date)}</span>
            <b className="grow ellipsis">{b.name || '—'}</b>
            <span className={`mono ${b.amount < 0 ? '' : 'ok'}`} style={{ fontWeight: 600 }}>{money(b.amount)} {b.currency}</span>
          </div>
          {b.purpose && <div className="small muted">{b.purpose}</div>}
          {b.links.map(l => (
            <div key={l.id} className={`proposal ${l.state === 'proposed' ? 'open' : ''}`}>
              <div className="row" style={{ gap: 8 }}>
                <span className="small muted">{l.state === 'proposed' ? t('bankProposal') : '✓'}</span>
                <Link to={`/documents/${l.document_id}`} className="grow" style={{ fontWeight: 600 }}>{l.title}</Link>
                {l.state === 'proposed' && <>
                  <button className="btn sm primary" onClick={() => decide(l.id, true)}>{t('accept')}</button>
                  <button className="btn sm" onClick={() => decide(l.id, false)}>{t('reject')}</button>
                </>}
              </div>
              {l.state === 'proposed' && <div className="reasons">{l.reasons.map(r => <span key={r} className="chip small">{r}</span>)}</div>}
            </div>
          ))}
          {b.status !== 'linked' && (
            <div className="row" style={{ gap: 6 }}>
              <button className="btn sm ghost" onClick={() => setPicking(picking === b.id ? null : b.id)}>🔗 {t('bankLinkDoc')}</button>
              <button className="btn sm ghost" onClick={async () => { await call('POST', `/bookings/${b.id}/ignore`); load(); reload() }}>{b.status === 'ignored' ? t('bankNeedsDoc') : t('bankNoDoc')}</button>
            </div>
          )}
          {picking === b.id && <LinkPicker booking={b} onDone={() => { setPicking(null); load(); reload() }} />}
        </div>
      ))}
    </div>
  )
}

export function Transfers({ accounts }: { accounts: Account[] }) {
  const [cands, setCands] = useState<Candidate[]>([])
  const [pick, setPick] = useState<Record<string, Candidate & { on: boolean }>>({})
  const [acc, setAcc] = useState(accounts[0]?.id ?? '')
  const [date, setDate] = useState(new Date(Date.now() + 86400000).toISOString().slice(0, 10))
  const [version, setVersion] = useState('09')
  const [batches, setBatches] = useState<Batch[]>([])
  const [qr, setQr] = useState<string | null>(null)
  const load = async () => {
    const c = (await call<{ items: Candidate[] }>('GET', '/transfers/candidates')).items
    setCands(c); setPick(Object.fromEntries(c.map(x => [x.document_id, { ...x, on: false }])))
    setBatches((await call<{ items: Batch[] }>('GET', '/transfers')).items)
  }
  useEffect(() => { load().catch(err) }, [])
  const chosen = Object.values(pick).filter(x => x.on)
  const total = chosen.reduce((s, x) => s + (Number(x.amount) || 0), 0)
  const create = async (accept = false) => {
    try {
      const r = await call<{ id: string; filename: string }>('POST', '/transfers', { account_id: acc, execution_date: date, version, accept_warnings: accept,
        items: chosen.map(x => ({ document_id: x.document_id, name: x.name, iban: x.iban, bic: x.bic || null, amount: Number(x.amount), purpose: x.purpose })) })
      toast(r.filename); window.location.href = `/api/v1/transfers/${r.id}/file`; load(); changed()
    } catch (e) {
      const msg = (e as Error).message
      if (msg.startsWith('Bitte prüfen') && confirm(`${msg}\n\n${t('bankCreateAnyway')}`)) create(true); else err(e)
    }
  }
  const set = (id: string, patch: Partial<Candidate & { on: boolean }>) => setPick({ ...pick, [id]: { ...pick[id], ...patch } })
  return (
    <div className="col" style={{ gap: 12 }}>
      <p className="small muted" style={{ margin: 0 }}>{t('bankTransferHint')}</p>
      {cands.length === 0 && <p className="muted">{t('bankNoOpen')}</p>}
      {cands.map(c => {
        const x = pick[c.document_id]; if (!x) return null
        const rep = c.report
        return (
          <div key={c.document_id} className="card col" style={{ gap: 8, padding: 12 }}>
            <div className="row">
              <input type="checkbox" checked={x.on} disabled={!rep?.ok} onChange={e => set(c.document_id, { on: e.target.checked })} aria-label={c.title} />
              <Link to={`/documents/${c.document_id}`} className="grow" style={{ fontWeight: 600 }}>{c.title}</Link>
              {c.due_date && <span className="small muted">{t('due')} {fmtDate(c.due_date)}</span>}
              {c.prepared && <span className="chip small">{t('bankPrepared')} {fmtDate(c.prepared)}</span>}
              <button className="btn ghost" onClick={() => setQr(qr === c.document_id ? null : c.document_id)} title={t('bankQr')}>▦ QR</button>
            </div>
            <div className="row">
              <input className="field" style={{ width: 220 }} value={x.name} onChange={e => set(c.document_id, { name: e.target.value })} aria-label={t('bankPayee')} placeholder={t('bankPayee')} />
              <input className="field mono" style={{ width: 250 }} value={x.iban ?? ''} onChange={e => set(c.document_id, { iban: e.target.value })} aria-label="IBAN" placeholder="IBAN" />
              <input className="field mono" style={{ width: 110 }} value={x.amount ?? ''} onChange={e => set(c.document_id, { amount: Number(e.target.value.replace(',', '.')) })} aria-label={t('amount')} />
              <input className="field grow" style={{ minWidth: 160 }} value={x.purpose} onChange={e => set(c.document_id, { purpose: e.target.value })} aria-label={t('bankPurpose')} />
            </div>
            {rep && <div className="small">{rep.ok ? <span className="ok">✓ IBAN {rep.bank ? `· ${rep.bank.name}` : ''}{rep.known_names.length ? ` · ${t('bankKnownAs')} ${rep.known_names.join(', ')}` : ''}</span> : <span className="warn">✗ {rep.problem}</span>}</div>}
            {!rep && <div className="small warn">{t('bankNoIban')}</div>}
            {rep?.warnings.map(w => <div key={w} className="small warnbox">⚠ {w}</div>)}
            {qr === c.document_id && <GiroCode id={c.document_id} name={x.name} iban={x.iban ?? ''} amount={x.amount ?? undefined} purpose={x.purpose} />}
          </div>
        )
      })}
      {cands.length > 0 && (
        <div className="card row" style={{ position: 'sticky', bottom: 0 }}>
          <select className="field" style={{ width: 230 }} value={acc} onChange={e => setAcc(e.target.value)} aria-label={t('bankFrom')}>
            {accounts.map(a => <option key={a.id} value={a.id}>{a.name} · {a.iban.slice(-6)}</option>)}
          </select>
          <label className="row small">{t('bankExecution')} <input className="field" type="date" style={{ width: 160 }} value={date} onChange={e => setDate(e.target.value)} /></label>
          <select className="field" style={{ width: 170 }} value={version} onChange={e => setVersion(e.target.value)} aria-label="pain.001">
            <option value="09">pain.001.001.09</option><option value="03">pain.001.001.03 ({t('bankOlder')})</option>
          </select>
          <b className="grow" style={{ textAlign: 'right' }}>{chosen.length} · {money(total)} EUR</b>
          <button className="btn primary" disabled={!chosen.length || !acc} onClick={() => create()}>⬇ {t('bankCreateFile')}</button>
        </div>
      )}
      {!accounts.length && cands.length > 0 && <p className="small warn">{t('bankNeedAccount')}</p>}
      {batches.length > 0 && (
        <div className="col">
          <h2>{t('bankFiles')}</h2>
          {batches.map(b => <div key={b.id} className="row small"><a href={`/api/v1/transfers/${b.id}/file`} className="mono grow">{b.filename}</a><span>{b.count} · {money(b.total)} EUR · {fmtDate(b.execution_date)}</span></div>)}
        </div>
      )}
    </div>
  )
}

export function AccountsPage() {
  const [items, setItems] = useState<Account[]>([])
  const [blz, setBlz] = useState(false)
  const [sel, setSel] = useState<string | null>(null)
  const [tab, setTab] = useState<'bookings' | 'transfer'>('bookings')
  const [nu, setNu] = useState({ name: '', iban: '', holder: '' })
  const [adding, setAdding] = useState(false)
  const load = async () => { const r = await call<{ items: Account[]; blz_list: boolean }>('GET', '/accounts'); setItems(r.items); setBlz(r.blz_list); if (!sel && r.items[0]) setSel(r.items[0].id) }
  useEffect(() => { load().catch(err) }, [])
  const acc = items.find(a => a.id === sel)
  const upload = async (file: File) => {
    if (!acc) return
    const form = new FormData(); form.append('file', file, file.name)
    const r = await fetch(`/api/v1/accounts/${acc.id}/import`, { method: 'POST', body: form })
    const j = await r.json()
    if (!r.ok) return toast(`${t('error')}: ${j.detail}`)
    toast(t('bankImported', j.new, j.duplicates, j.proposals)); load(); changed()
  }
  return (
    <section className="col" style={{ gap: 18 }}>
      <div className="page-head">
        <h1 className="row" style={{ gap: 8 }}>{t('accounts')} <HelpLink topic="accounts" /></h1>
        <div className="row">
          <button className={`btn ${tab === 'bookings' ? 'primary' : 'ghost'}`} onClick={() => setTab('bookings')}>{t('bankBookings')}</button>
          <button className={`btn ${tab === 'transfer' ? 'primary' : 'ghost'}`} onClick={() => setTab('transfer')}>{t('bankTransfer')}</button>
        </div>
      </div>
      {tab === 'transfer' ? <Transfers accounts={items} /> : <>
        <div className="acc-grid">
          {items.map(a => (
            <button key={a.id} className={`card acc ${a.id === sel ? 'sel' : ''}`} onClick={() => setSel(a.id)}>
              <b>{a.name}</b>
              <span className="mono small muted">{a.iban.replace(/(.{4})/g, '$1 ')}</span>
              <span className="balance">{a.balance != null ? `${money(a.balance)} EUR` : '—'}</span>
              <span className="small muted">{t('bankStats', a.bookings, a.unlinked, a.proposals)}</span>
            </button>
          ))}
          {!adding && <button className="card acc add" onClick={() => setAdding(true)}>+ {t('bankNewAccount')}</button>}
          {adding && (
            <form className="card acc col" style={{ gap: 6 }} onSubmit={async e => { e.preventDefault(); try { await call('POST', '/accounts', nu); setNu({ name: '', iban: '', holder: '' }); setAdding(false); load() } catch (x) { err(x) } }}>
              <input className="field" autoFocus value={nu.name} onChange={e => setNu({ ...nu, name: e.target.value })} placeholder={t('bankAccountName')} aria-label={t('name')} />
              <input className="field mono" value={nu.iban} onChange={e => setNu({ ...nu, iban: e.target.value })} placeholder="IBAN" aria-label="IBAN" />
              <input className="field" value={nu.holder} onChange={e => setNu({ ...nu, holder: e.target.value })} placeholder={t('bankHolder')} aria-label={t('bankHolder')} />
              <div className="row" style={{ gap: 6 }}><button className="btn sm primary">{t('create')}</button><button type="button" className="btn sm ghost" onClick={() => setAdding(false)}>{t('back')}</button></div>
            </form>
          )}
        </div>
        {acc && (
          <div className="row" style={{ alignItems: 'center' }}>
            <label className="btn primary">⬆ {t('bankImport')}<input type="file" hidden accept=".xml,.sta,.mt940,.940,.csv,.txt" onChange={e => { const f = e.target.files?.[0]; if (f) upload(f); e.target.value = '' }} /></label>
            <span className="small muted grow">CAMT.053 · MT940 · CSV</span>
            {!blz && <label className="btn sm ghost" title={t('bankBlzHint')}>BLZ-Liste<input type="file" hidden accept=".txt" onChange={async e => { const f = e.target.files?.[0]; if (!f) return; const fd = new FormData(); fd.append('file', f); const r = await fetch('/api/v1/banking/blz', { method: 'POST', body: fd }); const j = await r.json(); toast(r.ok ? `${j.banks} Banken` : j.detail); load() }} /></label>}
          </div>
        )}
        {acc && <Bookings acc={acc} reload={load} />}
        {!items.length && <p className="muted">{t('bankNoAccounts')}</p>}
      </>}
    </section>
  )
}
