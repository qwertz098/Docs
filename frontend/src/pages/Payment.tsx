// Payment box next to an invoice: payee, IBAN check (check digits, bank, own history), the code to scan with the
// banking app – GiroCode for euro, Swiss QR-bill for CHF/EUR to a Swiss or Liechtenstein IBAN – and the bookings
// linked to the invoice. A payment QR code printed on the scanned invoice can be read into the box.
import { useEffect, useState } from 'react'
import { send, http, errorText } from '../lib/http'
import { fmtDate } from '../lib/docs'
import { editAmount, fmtAmount, parseAmount } from '../lib/format'
import { useBusy } from '../lib/hooks'
import { toast } from '../lib/toast'
import { t } from '../i18n'

type Report = { ok: boolean; problem?: string | null; bank?: { name: string; place?: string | null } | null; known_names: string[]; warnings: string[] }
type Address = { street?: string | null; number?: string | null; postal_code?: string | null; town?: string | null; country?: string | null }
type PaymentData = { name: string; iban?: string | null; bic?: string | null; amount?: number | null; currency: string; purpose: string; prepared?: string | null
  report?: Report | null; reference?: string | null; address: Address; girocode: boolean; qrbill: boolean; qr_read?: { kind: string } | null }
type BookingRow = { link_id: string; state: string; date: string; amount: number; currency?: string; name?: string | null; reasons: string[] }

/** A code from the server as a picture; edits in the fields change it at once (debounced). */
function useCode(path: string, query: Record<string, string | number | undefined>) {
  const [svg, setSvg] = useState('')
  const [problem, setProblem] = useState('')
  const key = JSON.stringify(query)
  useEffect(() => {
    const q = new URLSearchParams()
    for (const [k, v] of Object.entries(JSON.parse(key) as Record<string, string | number | undefined>)) if (v !== undefined && v !== '') q.set(k, String(v))
    const ctl = new AbortController()
    const timer = setTimeout(async () => {
      try {
        const r = await send('GET', `${path}?${q}`, { signal: ctl.signal })
        setSvg(URL.createObjectURL(await r.blob())); setProblem('')
      } catch (e) { if ((e as Error).name !== 'AbortError') { setSvg(''); setProblem(errorText(e)) } }
    }, 250)
    return () => { clearTimeout(timer); ctl.abort() }
  }, [path, key])
  return { svg, problem }
}

/** The GiroCode (EPC QR, euro only). */
export function GiroCode({ id, name, iban, amount, purpose }: { id: string; name?: string; iban?: string; amount?: number; purpose?: string }) {
  const { svg, problem } = useCode(`/documents/${id}/girocode.svg`, { name, iban, amount: amount || undefined, purpose })
  return (
    <div className="girocode">
      {svg ? <img src={svg} alt={t('bankQr')} width={190} height={190} /> : <div className="small warn" style={{ width: 190 }}>{problem}</div>}
      <div className="small muted">{t('bankQrHint')}</div>
    </div>
  )
}

/** The Swiss QR-bill code (CHF or EUR to a Swiss or Liechtenstein IBAN); address and reference come from the invoice. */
export function QrBill({ id, name, iban, amount, currency, message, address, reference }: {
  id: string; name?: string; iban?: string; amount?: number; currency?: string; message?: string; address?: Address; reference?: string | null
}) {
  const a = address ?? {}
  const { svg, problem } = useCode(`/documents/${id}/qrbill.svg`, { name, iban, amount: amount || undefined, currency, message,
    street: a.street ?? undefined, number: a.number ?? undefined, postal_code: a.postal_code ?? undefined, town: a.town ?? undefined,
    country: a.country ?? undefined, reference: reference ?? undefined })
  return (
    <div className="girocode">
      {svg ? <img src={svg} alt={t('bankQrBill')} width={190} height={190} /> : <div className="small warn" style={{ width: 190 }}>{problem}</div>}
      <div className="small muted">{t('bankQrBillHint')}</div>
    </div>
  )
}

export function PaymentBox({ id, version }: { id: string; version: string }) {
  const [data, setData] = useState<PaymentData | null>(null)
  const [rows, setRows] = useState<BookingRow[]>([])
  const [edit, setEdit] = useState<{ name: string; iban: string; amount: string; purpose: string } | null>(null)
  const [adr, setAdr] = useState<Address & { reference: string }>({ reference: '' })
  const [busy, run] = useBusy()
  const take = (j: { data: PaymentData; bookings?: BookingRow[] }) => {
    setData(j.data); setRows(j.bookings ?? [])
    setEdit({ name: j.data.name ?? '', iban: j.data.iban ?? '', amount: editAmount(j.data.amount), purpose: j.data.purpose ?? '' })
    setAdr({ ...j.data.address, reference: j.data.reference ?? '' })
  }
  useEffect(() => {
    http.get<{ data: PaymentData; bookings?: BookingRow[] }>(`/documents/${id}/payment`).then(take).catch(() => setData(null))
  }, [id, version])
  if (!data || !edit) return null
  const rep = data.report
  const swiss = ['CH', 'LI'].includes(edit.iban.replace(/\s/g, '').slice(0, 2).toUpperCase()) && ['CHF', 'EUR'].includes(data.currency)
  const readQr = () => run(async () => {
    const j = await http.post<{ data: PaymentData; bookings?: BookingRow[] }>(`/documents/${id}/payment-qr`)
    take(j); toast(j.data.qr_read ? t('bankQrFound') : t('bankQrNone'))
  })
  const saveAdr = () => run(async () => { take(await http.post(`/documents/${id}/payee`, { ...adr })) }, t('saved'))
  const field = (k: keyof Address, label: string, width?: number) => (
    <input className="field" style={width ? { width } : undefined} value={adr[k] ?? ''} placeholder={label} aria-label={label} onChange={e => setAdr({ ...adr, [k]: e.target.value })} />
  )
  return (
    <div className="card col" style={{ gap: 10 }}>
      <div className="row"><b className="grow">{t('bankPay')}</b>{data.prepared && <span className="chip small">{t('bankPrepared')} {fmtDate(data.prepared)}</span>}
        <button className="btn sm ghost" disabled={busy} onClick={readQr} title={t('bankReadQrHint')}>▦ {t('bankReadQr')}</button></div>
      <div className="row" style={{ alignItems: 'flex-start' }}>
        <div className="col grow" style={{ gap: 6, minWidth: 220 }}>
          <input className="field" value={edit.name} onChange={e => setEdit({ ...edit, name: e.target.value })} placeholder={t('bankPayee')} aria-label={t('bankPayee')} />
          <input className="field mono" value={edit.iban} onChange={e => setEdit({ ...edit, iban: e.target.value })} placeholder={t('iban')} aria-label={t('iban')} />
          <div className="row" style={{ flexWrap: 'nowrap' }}>
            <input className="field mono grow" inputMode="decimal" value={edit.amount} aria-invalid={Number.isNaN(parseAmount(edit.amount))} onChange={e => setEdit({ ...edit, amount: e.target.value })} placeholder={t('amount')} aria-label={t('amount')} />
            <span className="chip mono" title={t('bankCurrency')}>{data.currency}</span>
          </div>
          <input className="field" value={edit.purpose} onChange={e => setEdit({ ...edit, purpose: e.target.value })} placeholder={t('bankPurpose')} aria-label={t('bankPurpose')} />
          {rep && edit.iban.replace(/\s/g, '').toUpperCase() === (data.iban ?? '') && (
            <div className="small">{rep.ok ? <span className="ok">✓ {t('iban')}{rep.bank ? ` · ${rep.bank.name}` : ''}{rep.known_names.length ? ` · ${t('bankKnownAs')} ${rep.known_names.join(', ')}` : ''}</span> : <span className="warn">✗ {rep.problem}</span>}</div>
          )}
          {rep?.warnings.map(w => <div key={w} className="small warnbox">⚠ {w}</div>)}
          {swiss && (
            <div className="col qrbill" style={{ gap: 6 }}>
              <b className="small">{t('bankQrBill')}</b>
              <div className="kv">{field('street', t('bankStreet'))}{field('number', t('bankNumber'))}{field('postal_code', t('bankPostal'))}{field('town', t('bankTown'))}</div>
              <div className="row">
                {field('country', t('bankCountry'), 80)}
                <input className="field mono grow" value={adr.reference ?? ''} placeholder={t('bankReference')} aria-label={t('bankReference')} onChange={e => setAdr({ ...adr, reference: e.target.value })} />
                <button className="btn sm" disabled={busy} onClick={saveAdr}>{t('save')}</button>
              </div>
            </div>
          )}
          {!data.girocode && !swiss && <div className="small muted">{t('bankNotEuro', data.currency)}</div>}
        </div>
        {swiss ? <QrBill id={id} name={edit.name} iban={edit.iban} amount={parseAmount(edit.amount) || undefined} currency={data.currency} message={edit.purpose} address={adr} reference={adr.reference} />
          : data.girocode ? <GiroCode id={id} name={edit.name} iban={edit.iban} amount={parseAmount(edit.amount) || undefined} purpose={edit.purpose} /> : null}
      </div>
      {rows.map(r => <div key={r.link_id} className="row small"><span>{r.state === 'confirmed' ? '✓' : t('bankProposal')}</span><span className="grow">{fmtDate(r.date)} · {r.name}</span><span className="mono">{fmtAmount(r.amount, r.currency || data.currency)}</span></div>)}
    </div>
  )
}
