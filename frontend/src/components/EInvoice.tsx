// An e-invoice kept as a document – an XRechnung (XML) or a PDF with the invoice XML attached (ZUGFeRD, Factur-X) –
// shown as a table instead of XML: seller, buyer, number, dates, references, the lines, taxes and totals, and the
// plausibility warnings in the reader's language. Read from the stored file by the command document.einvoice (the
// shared library werkbank-einvoice); Docs books nothing. On a PDF the page stays the view: the data fold out below.
import type { ReactNode } from 'react'
import { api, type EInvoice, type EInvoiceParty } from '../api'
import { Load } from './Load'
import { fmtDate } from '../lib/docs'
import { fmtAmount } from '../lib/format'
import { useLoad } from '../lib/hooks'
import { fmtNumber, t } from '../i18n'

const FORMAT: Record<string, string> = { cii: 'CII', ubl: 'UBL' }
// UNTDID 1001 type codes of a credit note (as the server's einvoice_docs.CREDIT_NOTE_CODES); every other one is an invoice
const CREDIT = ['81', '83', '261', '262', '296', '308', '381', '396', '420', '458', '532']
const kindKey = (e: EInvoice) => (CREDIT.includes(e.result.type_code ?? '') ? 'eiCreditNote' : 'eiInvoice')

function Party({ label, p }: { label: string; p: EInvoiceParty }) {
  const place = [p.zip, p.city].filter(Boolean).join(' ')
  return (
    <div><span className="muted">{label}</span><br />
      <b>{p.name ?? '–'}</b>
      {p.street && <div>{p.street}</div>}
      {(place || p.country) && <div>{[place, p.country].filter(Boolean).join(', ')}</div>}
      {p.vat_id && <div className="mono">{t('eiVatId')} {p.vat_id}</div>}
      {p.iban && <div className="mono">{t('iban')} {p.iban}{p.bic ? ` · ${p.bic}` : ''}</div>}
    </div>
  )
}

export function EInvoiceWarnings({ e }: { e: EInvoice }) {
  if (!e.warnings.length) return null
  return <ul className="ei-warn small" role="note">{e.warnings.map((w, i) => <li key={e.warning_codes[i] ?? i} className="warn">⚠ {w}</li>)}</ul>
}

function Table({ e, head = true }: { e: EInvoice; head?: boolean }) {
  const r = e.result, cur = r.currency ?? undefined
  return (
    <div className="col" style={{ gap: 10 }}>
      {head && <>
        <div className="row"><b className="grow">{t(kindKey(e))}</b>
          <span className="chip mono small" title={r.profile ?? undefined}>{FORMAT[r.format] ?? r.format}</span></div>
        <EInvoiceWarnings e={e} />
      </>}
      <div className="facts small">
        <div><span className="muted">{t('invoiceNo')}</span><br /><span className="mono">{r.number ?? '–'}</span></div>
        <div><span className="muted">{t('date')}</span><br />{fmtDate(r.issue_date)}</div>
        {r.due_date && <div><span className="muted">{t('due')}</span><br />{fmtDate(r.due_date)}</div>}
        {r.buyer_reference && <div><span className="muted">{t('eiBuyerRef')}</span><br /><span className="mono">{r.buyer_reference}</span></div>}
        {r.order_reference && <div><span className="muted">{t('eiOrderRef')}</span><br /><span className="mono">{r.order_reference}</span></div>}
        {r.payment_terms && <div><span className="muted">{t('eiTerms')}</span><br />{r.payment_terms}</div>}
      </div>
      <div className="facts small">
        <Party label={t('eiSeller')} p={r.seller} />
        <Party label={t('eiBuyer')} p={r.buyer} />
      </div>
      <div className="table-wrap">
        <table className="data-table small">
          <thead><tr><th>{t('eiPos')}</th><th>{t('eiItem')}</th><th className="num">{t('eiQty')}</th><th className="num">{t('eiUnitPrice')}</th>
            <th className="num">{t('eiTaxRate')}</th><th className="num">{t('eiNet')}</th></tr></thead>
          <tbody>{r.lines.map((ln, i) => (
            <tr key={i}>
              <td className="mono">{ln.pos}</td>
              <td className="break">{ln.text}{ln.description && <div className="muted">{ln.description}</div>}{ln.seller_item_id && <div className="muted mono">{ln.seller_item_id}</div>}</td>
              <td className="num">{ln.qty != null ? fmtNumber(ln.qty, Number.isInteger(ln.qty) ? 0 : 2) : ''} <span className="muted">{ln.unit}</span></td>
              <td className="num">{fmtAmount(ln.unit_price, cur)}</td>
              <td className="num">{ln.tax_rate != null ? `${fmtNumber(ln.tax_rate, Number.isInteger(ln.tax_rate) ? 0 : 2)} %` : ''}</td>
              <td className="num">{fmtAmount(ln.net, cur)}</td>
            </tr>
          ))}</tbody>
          <tfoot>
            {([['eiNet', r.totals.net], ['eiTax', r.totals.tax], ['eiGross', r.totals.gross], ['eiDue', r.totals.due]] as const).map(([k, v]) => v != null && (
              <tr key={k}><td colSpan={5} className="num muted">{t(k)}</td><td className="num">{k === 'eiGross' ? <b>{fmtAmount(v, cur)}</b> : fmtAmount(v, cur)}</td></tr>
            ))}
          </tfoot>
        </table>
      </div>
      <div className="small muted">{t('eiNothingBooked')}</div>
    </div>
  )
}

/** The invoice as a table (an XRechnung: the document's view). */
export function EInvoiceTable({ id, version = '' }: { id: string; version?: string }) {
  const state = useLoad(() => api.einvoice(id), [id, version])
  return <Load state={state}>{e => <div className="card col ei-view"><Table e={e} /></div>}</Load>
}

/** A PDF with an e-invoice: its warnings, the data folded out on request. */
export function EInvoiceCard({ id, version = '', children }: { id: string; version?: string; children?: ReactNode }) {
  const state = useLoad(() => api.einvoice(id), [id, version])
  return (
    <Load state={state}>{e => (
      <div className="card col ei-view">
        <div className="row small"><b className="grow">{t(kindKey(e))}</b>
          <span className="chip small">{t('eiEmbedded')}</span>
          <span className="chip mono small" title={e.result.profile ?? undefined}>{FORMAT[e.result.format] ?? e.result.format}</span></div>
        <EInvoiceWarnings e={e} />
        {children}
        <details><summary className="small">{t('eiShowData')}</summary><Table e={e} head={false} /></details>
      </div>
    )}</Load>
  )
}
