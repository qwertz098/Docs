// A bank exchange file kept as a document – a statement (camt.053/052, MT940, CSV) or a payment file (pain.001) – shown
// as a table instead of XML or CSV: account, period or execution date, total, then date, amount, counterparty and
// purpose of every entry. Read from the stored file by the command document.bank_file; Docs books and matches nothing.
import { api } from '../api'
import { Load } from './Load'
import { fmtDate } from '../lib/docs'
import { fmtAmount } from '../lib/format'
import { useLoad } from '../lib/hooks'
import { t } from '../i18n'

const FORMAT: Record<string, string> = { camt: 'camt.053/052', mt940: 'MT940', csv: 'CSV', pain001: 'pain.001' }

export function BankFileTable({ id, version = '' }: { id: string; version?: string }) {
  const state = useLoad(() => api.bankFile(id), [id, version])
  return (
    <Load state={state}>{f => {
      const cur = f.currency ?? undefined
      return (
        <div className="card col bank-file" style={{ gap: 10 }}>
          <div className="row"><b className="grow">{t(f.kind === 'payment' ? 'bfPaymentFile' : 'bfStatement')}</b><span className="chip mono small">{FORMAT[f.format] ?? f.format}</span></div>
          <div className="facts small">
            {f.account_iban && <div><span className="muted">{t('bfAccount')}</span><br /><span className="mono">{f.account_iban}</span></div>}
            {f.holder && <div><span className="muted">{t('bfHolder')}</span><br />{f.holder}</div>}
            {f.kind === 'payment'
              ? <div><span className="muted">{t('bfExecution')}</span><br />{fmtDate(f.execution_date)}</div>
              : <div><span className="muted">{t('bfPeriod')}</span><br />{fmtDate(f.period_from)} – {fmtDate(f.period_to)}</div>}
            {/* one total per currency, never added up */}
            <div><span className="muted">{t('bfTotal')}</span>{[[cur, f.total] as const, ...Object.entries(f.total_others ?? {})].map(([c, v]) => <div key={c ?? ''}><b>{fmtAmount(v, c ?? undefined)}</b></div>)}</div>
            <div><span className="muted">{t('bfEntries')}</span><br />{f.count}</div>
            {f.closing_balance != null && <div><span className="muted">{t('bfClosing')}</span><br />{fmtAmount(f.closing_balance, cur)} · {fmtDate(f.closing_date)}</div>}
          </div>
          <div className="table-wrap">
            <table className="data-table small">
              <thead><tr><th>{t('date')}</th><th className="num">{t('amount')}</th><th>{t(f.kind === 'payment' ? 'bfPayee' : 'bfCounterparty')}</th><th>{t('bfPurpose')}</th></tr></thead>
              <tbody>{f.rows.map((r, i) => (
                <tr key={i}>
                  <td>{fmtDate(r.date)}</td>
                  <td className={`num ${r.amount != null && r.amount < 0 ? 'out' : ''}`}>{fmtAmount(r.amount, r.currency ?? cur)}</td>
                  <td className="break">{r.name}{r.iban && <div className="muted mono">{r.iban}</div>}</td>
                  <td className="break">{r.purpose}</td>
                </tr>
              ))}</tbody>
            </table>
          </div>
          {f.truncated && <div className="small muted">{t('bfTruncated', f.rows.length, f.count)}</div>}
          <div className="small muted">{t('bfNothingBooked')}</div>
        </div>
      )
    }}</Load>
  )
}
