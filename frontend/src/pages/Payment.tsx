// Payment box next to an invoice: payee, IBAN check (check digits, bank, own history), GiroCode to scan with the
// banking app, and the bookings linked to the invoice.
import { useEffect, useState } from 'react'
import { send, http, errorText } from '../lib/http'
import { fmtDate } from '../lib/docs'
import { editAmount, fmtAmount, parseAmount } from '../lib/format'
import { t } from '../i18n'

type Report = { ok: boolean; problem?: string | null; bank?: { name: string; place?: string } | null; known_names: string[]; warnings: string[] }
type PaymentData = { name: string; iban?: string | null; bic?: string | null; amount?: number | null; purpose: string; prepared?: string | null; report?: Report | null }
type BookingRow = { link_id: string; state: string; date: string; amount: number; name?: string | null; reasons: string[] }

/** The GiroCode as a picture; edits in the fields above change it at once. */
export function GiroCode({ id, name, iban, amount, purpose }: { id: string; name?: string; iban?: string; amount?: number; purpose?: string }) {
  const [svg, setSvg] = useState('')
  const [problem, setProblem] = useState('')
  useEffect(() => {
    const q = new URLSearchParams()
    if (name) q.set('name', name)
    if (iban) q.set('iban', iban)
    if (amount) q.set('amount', String(amount))
    if (purpose) q.set('purpose', purpose)
    const ctl = new AbortController()
    const timer = setTimeout(async () => {
      try {
        const r = await send('GET', `/documents/${id}/girocode.svg?${q}`, { signal: ctl.signal })
        setSvg(URL.createObjectURL(await r.blob())); setProblem('')
      } catch (e) { if ((e as Error).name !== 'AbortError') { setSvg(''); setProblem(errorText(e)) } }
    }, 250)
    return () => { clearTimeout(timer); ctl.abort() }
  }, [id, name, iban, amount, purpose])
  return (
    <div className="girocode">
      {svg ? <img src={svg} alt={t('bankQr')} width={190} height={190} /> : <div className="small warn" style={{ width: 190 }}>{problem}</div>}
      <div className="small muted">{t('bankQrHint')}</div>
    </div>
  )
}

export function PaymentBox({ id, version }: { id: string; version: string }) {
  const [data, setData] = useState<PaymentData | null>(null)
  const [rows, setRows] = useState<BookingRow[]>([])
  const [edit, setEdit] = useState<{ name: string; iban: string; amount: string; purpose: string } | null>(null)
  useEffect(() => {
    http.get<{ data: PaymentData; bookings?: BookingRow[] }>(`/documents/${id}/payment`).then(j => {
      setData(j.data); setRows(j.bookings ?? [])
      setEdit({ name: j.data.name ?? '', iban: j.data.iban ?? '', amount: editAmount(j.data.amount), purpose: j.data.purpose ?? '' })
    }).catch(() => setData(null))
  }, [id, version])
  if (!data || !edit) return null
  const rep = data.report
  return (
    <div className="card col" style={{ gap: 10 }}>
      <div className="row"><b className="grow">{t('bankPay')}</b>{data.prepared && <span className="chip small">{t('bankPrepared')} {fmtDate(data.prepared)}</span>}</div>
      <div className="row" style={{ alignItems: 'flex-start' }}>
        <div className="col grow" style={{ gap: 6, minWidth: 220 }}>
          <input className="field" value={edit.name} onChange={e => setEdit({ ...edit, name: e.target.value })} placeholder={t('bankPayee')} aria-label={t('bankPayee')} />
          <input className="field mono" value={edit.iban} onChange={e => setEdit({ ...edit, iban: e.target.value })} placeholder={t('iban')} aria-label={t('iban')} />
          <input className="field mono" inputMode="decimal" value={edit.amount} aria-invalid={Number.isNaN(parseAmount(edit.amount))} onChange={e => setEdit({ ...edit, amount: e.target.value })} placeholder={t('amount')} aria-label={t('amount')} />
          <input className="field" value={edit.purpose} onChange={e => setEdit({ ...edit, purpose: e.target.value })} placeholder={t('bankPurpose')} aria-label={t('bankPurpose')} />
          {rep && edit.iban.replace(/\s/g, '').toUpperCase() === (data.iban ?? '') && (
            <div className="small">{rep.ok ? <span className="ok">✓ {t('iban')}{rep.bank ? ` · ${rep.bank.name}` : ''}{rep.known_names.length ? ` · ${t('bankKnownAs')} ${rep.known_names.join(', ')}` : ''}</span> : <span className="warn">✗ {rep.problem}</span>}</div>
          )}
          {rep?.warnings.map(w => <div key={w} className="small warnbox">⚠ {w}</div>)}
        </div>
        <GiroCode id={id} name={edit.name} iban={edit.iban} amount={parseAmount(edit.amount) || undefined} purpose={edit.purpose} />
      </div>
      {rows.map(r => <div key={r.link_id} className="row small"><span>{r.state === 'confirmed' ? '✓' : t('bankProposal')}</span><span className="grow">{fmtDate(r.date)} · {r.name}</span><span className="mono">{fmtAmount(r.amount, 'EUR')}</span></div>)}
    </div>
  )
}
