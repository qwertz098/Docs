// A receipt's TSE code (KassenSichV): what the server read from it locally – date and time, the gross amounts per VAT
// rate, the total, the payments and the TSE's numbers. Shown on the document page of a scanned receipt and after a QR
// code was read under Scan. The signature is not checked; Docs books nothing.
import type { ReactNode } from 'react'
import type { ReceiptData } from '../api'
import { fmtDate } from '../lib/docs'
import { fmtAmount } from '../lib/format'
import { t, type Key } from '../i18n'

// the five VAT categories of the code, in its order (DSFinV-K VAT keys 1–5)
const RATES: [string, Key][] = [['normal', 'rcRateNormal'], ['reduced', 'rcRateReduced'], ['average_24_1_3', 'rcRateAvg3'],
  ['average_24_1_2', 'rcRateAvg2'], ['zero', 'rcRateZero']]
const PAY: Record<string, Key> = { cash: 'rcCash', non_cash: 'rcNonCash', other: 'rcPayOther' }
const KNOWN_WARNINGS = ['payments_mismatch', 'bad_amounts', 'few_amounts', 'bad_payments', 'bad_time', 'no_amounts']

export function ReceiptFacts({ r }: { r: ReceiptData }) {
  const cur = r.currency ?? 'EUR'
  const rates = RATES.filter(([k]) => (r.amounts?.[k] ?? 0) !== 0)
  return (
    <div className="col" style={{ gap: 10 }}>
      <div className="facts small">
        <div><span className="muted">{t('date')}</span><br />{r.date ? `${fmtDate(r.date)}${r.time ? ` ${r.time.slice(0, 5)}` : ''}` : '–'}</div>
        {r.total != null && <div><span className="muted">{t('rcTotal')}</span><br /><b>{fmtAmount(r.total, cur)}</b></div>}
        {r.kind && r.kind !== 'Beleg' && <div><span className="muted">{t('rcKind')}</span><br /><span className="mono">{r.kind}</span></div>}
      </div>
      {rates.length > 0 && (
        <div className="table-wrap">
          <table className="data-table small">
            <thead><tr><th>{t('rcRate')}</th><th className="num">{t('rcGross')}</th></tr></thead>
            <tbody>{rates.map(([k, label]) => <tr key={k}><td>{t(label)}</td><td className="num">{fmtAmount(r.amounts![k], cur)}</td></tr>)}</tbody>
          </table>
        </div>
      )}
      {(r.payments?.length ?? 0) > 0 && (
        <div className="small"><span className="muted">{t('rcPayments')}:</span>{' '}
          {r.payments!.map((p, i) => <span key={i}>{i > 0 && ', '}{t(PAY[p.type] ?? 'rcPayOther')} {fmtAmount(p.amount, p.currency)}</span>)}</div>
      )}
      {r.warnings.filter(w => KNOWN_WARNINGS.includes(w)).map(w => <div key={w} className="warn small" role="note">⚠ {t(w === 'payments_mismatch' ? 'rcWarnPayments' : 'rcWarnUnreadable')}</div>)}
      <details className="small"><summary>{t('rcTse')}</summary>
        <div className="facts small" style={{ marginTop: 6 }}>
          {r.client_serial && <div><span className="muted">{t('rcTill')}</span><br /><span className="mono break">{r.client_serial}</span></div>}
          {r.transaction && <div><span className="muted">{t('rcTransaction')}</span><br /><span className="mono">{r.transaction}</span></div>}
          {r.signature_counter && <div><span className="muted">{t('rcCounter')}</span><br /><span className="mono">{r.signature_counter}</span></div>}
          {r.tse_serial && <div><span className="muted">{t('rcTseSerial')}</span><br /><span className="mono break">{r.tse_serial}</span></div>}
        </div>
        <div className="muted" style={{ marginTop: 6 }}>{t('rcNotChecked')}</div>
      </details>
    </div>
  )
}

/** The receipt card of a scanned receipt on its document page; `children`: the "Take over" row. */
export function ReceiptCard({ r, children }: { r: ReceiptData; children?: ReactNode }) {
  return (
    <div className="card col ei-view rc-view">
      <div className="row small"><b className="grow">🧾 {t('rcTitle')}</b><span className="chip small">{t('rcFromQr')}</span></div>
      {children}
      <ReceiptFacts r={r} />
    </div>
  )
}
