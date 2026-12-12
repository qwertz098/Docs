// Contracts & accounts: one card per contract (account, loan, pension, insurance, savings, other) with its latest
// value and a small history line. The detail shows the history (values from documents: proposals to accept),
// the documents of the contract and, for accounts, the payment matching. A second tab makes SEPA transfer files.
import { useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import type { DocSummary, Target } from '../api'
import { DocTile } from '../components/DocTile'
import { HelpLink } from '../components/HelpLink'
import { RecipientsField } from '../components/Recipients'
import { useTargets } from '../lib/recipients'
import { ErrorBox, Load } from '../components/Load'
import { fmtDate } from '../lib/docs'
import { fmtAmount, parseAmount } from '../lib/format'
import { http } from '../lib/http'
import { useBusy, useLoad, usePageTitle } from '../lib/hooks'
import { afterUndo, useHidden } from '../lib/toast'
import { t, type Key } from '../i18n'
import { AccountForm, Bookings, StatementImport, Transfers, type Account } from './Accounts'
import { differs, useUnsaved } from '../lib/unsaved'

type Value = { id: string; at: string; label: string; value: number; state: string; document_id?: string | null }
type Contract = { id: string; kind: string; name: string; provider?: string | null; number?: string | null; iban?: string | null; account_id?: string | null
  amount?: number | null; currency?: string; interval?: string | null; start?: string | null; end?: string | null; notice_until?: string | null; note?: string | null
  space_id?: string | null; remind_to?: Target[] | null
  latest?: Value | null; history: Value[]; proposals: number; documents: number; docs?: DocSummary[] }

const KINDS = ['account', 'loan', 'pension', 'insurance', 'savings', 'other'] as const
const ICON: Record<string, string> = { account: '🏦', loan: '🏠', pension: '🌱', insurance: '🛡', savings: '💰', other: '📄' }
const money = (n: number, currency?: string) => fmtAmount(n, currency || 'EUR')

/** History as a line per label; points that are only proposed are drawn hollow. */
function Chart({ values, height = 140, mini = false, currency }: { values: Value[]; height?: number; mini?: boolean; currency?: string }) {
  const pts = values.filter(v => v.state !== 'rejected')
  if (pts.length < 2) return null
  const labels = [...new Set(pts.map(v => v.label))]
  const xs = pts.map(v => new Date(v.at).getTime()), ys = pts.map(v => v.value)
  const [x0, x1] = [Math.min(...xs), Math.max(...xs)], [y0, y1] = [Math.min(...ys), Math.max(...ys)]
  const W = 600, H = height, pad = mini ? 4 : 24
  const X = (x: number) => pad + ((x - x0) / Math.max(1, x1 - x0)) * (W - 2 * pad)
  const Y = (y: number) => H - pad - ((y - y0) / Math.max(1e-9, y1 - y0 || 1)) * (H - 2 * pad)
  const colors = ['var(--accent)', 'var(--warn)', 'var(--ok)', '#8E5BB5']
  return (
    <svg viewBox={`0 0 ${W} ${H}`} className={mini ? 'spark' : 'chart'} role="img" aria-label={labels.join(', ')} preserveAspectRatio="none">
      {labels.map((l, i) => {
        const line = pts.filter(v => v.label === l).sort((a, b) => a.at.localeCompare(b.at))
        return (
          <g key={l}>
            <polyline fill="none" stroke={colors[i % colors.length]} strokeWidth={mini ? 3 : 2.5} vectorEffect="non-scaling-stroke"
              points={line.map(v => `${X(new Date(v.at).getTime())},${Y(v.value)}`).join(' ')} />
            {!mini && line.map(v => <circle key={v.id} cx={X(new Date(v.at).getTime())} cy={Y(v.value)} r={4} fill={v.state === 'confirmed' ? colors[i % colors.length] : 'var(--panel)'} stroke={colors[i % colors.length]} strokeWidth={2}><title>{`${l}: ${money(v.value, currency)} (${fmtDate(v.at)})`}</title></circle>)}
          </g>
        )
      })}
    </svg>
  )
}

function ContractForm({ c, onSaved, onCancel }: { c: Partial<Contract>; onSaved: () => void; onCancel: () => void }) {
  const [x, setX] = useState<Partial<Contract> & { amountText?: string }>({ kind: 'insurance', currency: 'EUR', ...c, amountText: c.amount != null ? String(c.amount) : '' })
  const [start] = useState(x)
  useUnsaved(differs(x, start))
  const [busy, run] = useBusy()
  const targets = useTargets(x.space_id)
  const amount = parseAmount(x.amountText ?? '')
  const f = (k: keyof Contract, label: string, type = 'text') => (
    <label className="f">{label}<input className="field" type={type} value={String(x[k] ?? '')} onChange={e => setX({ ...x, [k]: e.target.value || null })} /></label>
  )
  return (
    <form className="card col" style={{ gap: 10 }} onSubmit={e => { e.preventDefault(); if (Number.isNaN(amount)) return; run(async () => { const { amountText: _a, ...rest } = x; void _a; await http.post('/contracts', { ...rest, amount }); onSaved() }, t('saved')) }}>
      <div className="row">
        <select className="field" style={{ width: 200 }} value={x.kind} onChange={e => setX({ ...x, kind: e.target.value })} aria-label={t('type')}>
          {KINDS.map(k => <option key={k} value={k}>{ICON[k]} {t(`ck_${k}` as Key)}</option>)}
        </select>
        <input className="field grow" required value={x.name ?? ''} placeholder={t('name')} onChange={e => setX({ ...x, name: e.target.value })} aria-label={t('name')} />
      </div>
      <div className="kv">
        {f('provider', t('cProvider'))}
        {f('number', t('cNumber'))}
        {f('iban', t('iban'))}
        <label className="f">{t('cAmount')}<input className="field mono" inputMode="decimal" value={x.amountText ?? ''} aria-invalid={Number.isNaN(amount)} onChange={e => setX({ ...x, amountText: e.target.value })} />
          {Number.isNaN(amount) && <span className="warn small">{t('amountInvalid', x.amountText ?? '')}</span>}</label>
        <label className="f">{t('bankCurrency')}<input className="field mono" maxLength={3} value={x.currency ?? ''} onChange={e => setX({ ...x, currency: e.target.value.toUpperCase() })} /></label>
        {f('start', t('cStart'), 'date')}
        {f('end', t('cEnd'), 'date')}
        {f('notice_until', t('cNotice'), 'date')}
      </div>
      <div className="small muted">{t('cNumberHint')}</div>
      {(x.notice_until || x.end) && <RecipientsField label={t('rmContractTo')} value={x.remind_to ?? []} onChange={to => setX({ ...x, remind_to: to })} targets={targets.data} emptyLabel={t('rmWriters')} />}
      <div className="row"><button className="btn primary" disabled={busy}>{t('save')}</button><button type="button" className="btn ghost" onClick={onCancel}>{t('back')}</button></div>
    </form>
  )
}

function Detail({ id, accounts, onChanged }: { id: string; accounts: Account[]; onChanged: () => void }) {
  const state = useLoad(() => http.get<Contract>(`/contracts/${id}`), [id])
  const [edit, setEdit] = useState(false)
  const [add, setAdd] = useState({ at: '', label: '', value: '' })
  const [busy, run] = useBusy()
  return <Load state={state}>{c => {
    const acc = accounts.find(a => a.id === c.account_id)
    const decide = (v: Value, accept: boolean) => run(async () => { await http.post(`/contract-values/${v.id}/decide`, { id: v.id, accept }); state.reload(); onChanged() })
    const props = c.history.filter(v => v.state === 'proposed')
    const value = parseAmount(add.value)
    return (
      <div className="col" style={{ gap: 14 }}>
        {edit ? <ContractForm c={c} onSaved={() => { setEdit(false); state.reload(); onChanged() }} onCancel={() => setEdit(false)} /> : (
          <div className="card col" style={{ gap: 8 }}>
            <div className="row"><h2 className="grow">{ICON[c.kind]} {c.name}</h2><button className="btn sm" onClick={() => setEdit(true)}>{t('edit')}</button></div>
            <div className="small muted">{[t(`ck_${c.kind}` as Key), c.provider, c.number, c.iban].filter(Boolean).join(' · ')}</div>
            <div className="row small" style={{ gap: 16 }}>
              {c.amount != null && <span>{t('cAmount')}: <b>{money(c.amount, c.currency)}</b></span>}
              {c.start && <span>{t('cStart')}: {fmtDate(c.start)}</span>}
              {c.end && <span>{t('cEnd')}: {fmtDate(c.end)}</span>}
              {c.notice_until && <span className="warn">{t('cNotice')}: {fmtDate(c.notice_until)}</span>}
            </div>
          </div>
        )}
        <div className="card col" style={{ gap: 10 }}>
          <div className="row"><b className="grow">{t('cHistory')}</b>{c.latest && <span className="small muted">{c.latest.label}: <b>{money(c.latest.value, c.currency)}</b> · {fmtDate(c.latest.at)}</span>}</div>
          <Chart values={c.history} currency={c.currency} />
          {props.map(v => (
            <div key={v.id} className="proposal open">
              <div className="row" style={{ gap: 8 }}>
                <span className="small muted">{t('bankProposal')}</span>
                <span className="grow">{v.label}: <b>{money(v.value, c.currency)}</b> · {fmtDate(v.at)} {v.document_id && <Link to={`/documents/${v.document_id}`} className="small">({t('cSource')})</Link>}</span>
                <button className="btn sm primary" disabled={busy} onClick={() => decide(v, true)}>{t('accept')}</button>
                <button className="btn sm" disabled={busy} onClick={() => decide(v, false)}>{t('reject')}</button>
              </div>
            </div>
          ))}
          {c.history.filter(v => v.state === 'confirmed').slice().reverse().slice(0, 12).map(v => (
            <div key={v.id} className="row small"><span className="mono muted" style={{ width: 90 }}>{fmtDate(v.at)}</span><span className="grow">{v.label}</span><b className="mono">{money(v.value, c.currency)}</b>{v.document_id && <Link to={`/documents/${v.document_id}`} aria-label={t('cSource')}>↗</Link>}</div>
          ))}
          <form className="row" onSubmit={e => { e.preventDefault(); if (!add.at || value === null || Number.isNaN(value)) return; run(async () => { await http.post(`/contracts/${c.id}/values`, { id: c.id, at: add.at, label: add.label || (c.latest?.label ?? t('cValue')), value }); setAdd({ at: '', label: '', value: '' }); state.reload(); onChanged() }) }}>
            <input className="field" type="date" style={{ width: 160 }} value={add.at} onChange={e => setAdd({ ...add, at: e.target.value })} aria-label={t('date')} />
            <input className="field" style={{ width: 200 }} value={add.label} placeholder={c.latest?.label ?? t('cValue')} onChange={e => setAdd({ ...add, label: e.target.value })} aria-label={t('cValue')} />
            <input className="field mono" style={{ width: 120 }} inputMode="decimal" value={add.value} placeholder={t('amountExample')} aria-invalid={Number.isNaN(value)} onChange={e => setAdd({ ...add, value: e.target.value })} aria-label={t('amount')} />
            <button className="btn sm" disabled={busy}>+ {t('cAddValue')}</button>
          </form>
        </div>
        {acc && <div className="card col" style={{ gap: 10 }}><b>{t('cMatching')}</b><Bookings acc={acc} reload={onChanged} /></div>}
        <div className="col" style={{ gap: 8 }}>
          <b>{t('cDocuments')} · {c.docs?.length ?? 0}</b>
          {!c.docs?.length && <p className="small muted" style={{ margin: 0 }}>{t('cNoDocs')}</p>}
          <div className="grid">{c.docs?.map(d => <DocTile key={d.id} d={d} />)}</div>
        </div>
      </div>
    )
  }}</Load>
}

export function ContractsPage() {
  usePageTitle(t('contractsNav'))
  const hidden = useHidden()
  const [params, setParams] = useSearchParams()
  const [adding, setAdding] = useState<'' | 'contract' | 'account'>('')
  const tab = params.get('tab') ?? 'contracts', sel = params.get('contract')
  const state = useLoad(async () => {
    const [a, b] = await Promise.all([http.get<{ items: Contract[] }>('/contracts'), http.get<{ items: Account[] }>('/accounts')])
    return { items: a.items, accounts: b.items }
  }, [])
  const items = state.data?.items ?? [], accounts = state.data?.accounts ?? []
  const open = (id: string | null) => setParams(p => { const q = new URLSearchParams(p); if (id) q.set('contract', id); else q.delete('contract'); return q })
  const current = items.find(c => c.id === sel)
  const acc = current ? accounts.find(a => a.id === current.account_id) : undefined
  return (
    <section className="col" style={{ gap: 16 }}>
      <div className="page-head">
        <h1 className="row" style={{ gap: 8 }}>{t('contractsNav')} <HelpLink topic="accounts" /></h1>
        <div className="row" role="tablist">
          <button role="tab" aria-selected={tab === 'contracts'} className={`btn ${tab === 'contracts' ? 'primary' : 'ghost'}`} onClick={() => setParams({})}>{t('contractsNav')}</button>
          <button role="tab" aria-selected={tab === 'transfer'} className={`btn ${tab === 'transfer' ? 'primary' : 'ghost'}`} onClick={() => setParams({ tab: 'transfer' })}>{t('bankTransfer')}</button>
        </div>
      </div>
      {state.error ? <ErrorBox error={state.error} onRetry={state.reload} /> : null}
      {!state.data && !state.error ? <p className="muted loading" role="status">{t('loading')}</p>
        : tab === 'transfer' ? <Transfers accounts={accounts} /> : current ? (
          <>
            <div className="row">
              <button className="btn sm ghost" onClick={() => open(null)}>← {t('contractsNav')}</button>
              <div className="grow" />
              {acc && <StatementImport acc={acc} onDone={state.reload} />}
              <button className="btn sm ghost danger" onClick={() => { const c = current; open(null); afterUndo(t('removedToast', c.name), c.id, async () => { await http.del(`/contracts/${c.id}`); state.reload() }) }}>{t('remove')}</button>
            </div>
            <Detail id={current.id} accounts={accounts} onChanged={state.reload} />
          </>
        ) : sel && state.data ? <ErrorBox error={new Error(t('notFound'))} /> : (
          <>
            {KINDS.filter(k => items.some(c => c.kind === k)).map(k => (
              <div key={k} className="col" style={{ gap: 8 }}>
                <h2 className="small muted">{ICON[k]} {t(`ck_${k}s` as Key)}</h2>
                <div className="acc-grid">
                  {items.filter(c => c.kind === k && !hidden.has(c.id)).map(c => (
                    <button key={c.id} className="card acc" onClick={() => open(c.id)}>
                      <div className="row" style={{ flexWrap: 'nowrap' }}><b className="grow ellipsis">{c.name}</b>{c.proposals > 0 && <span className="chip small warn" aria-label={t('proposalsCount', c.proposals)}>{c.proposals}</span>}</div>
                      <span className="small muted ellipsis">{[c.provider, c.number || c.iban].filter(Boolean).join(' · ') || ' '}</span>
                      <Chart values={c.history} height={40} mini currency={c.currency} />
                      <span className="balance">{c.latest ? money(c.latest.value, c.currency) : '—'}</span>
                      <span className="small muted">{c.latest ? `${c.latest.label} · ${fmtDate(c.latest.at)}` : t('cNoValue')}{c.notice_until ? ` · ${t('cNotice')} ${fmtDate(c.notice_until)}` : ''}</span>
                    </button>
                  ))}
                </div>
              </div>
            ))}
            {!items.length && <p className="muted">{t('cEmpty')}</p>}
            <div className="row">
              <button className="btn" aria-expanded={adding === 'contract'} onClick={() => setAdding(adding === 'contract' ? '' : 'contract')}>+ {t('cNew')}</button>
              <button className="btn" aria-expanded={adding === 'account'} onClick={() => setAdding(adding === 'account' ? '' : 'account')}>+ {t('bankNewAccount')}</button>
            </div>
            {adding === 'contract' && <ContractForm c={{}} onSaved={() => { setAdding(''); state.reload() }} onCancel={() => setAdding('')} />}
            {adding === 'account' && <AccountForm onDone={() => { setAdding(''); state.reload() }} onCancel={() => setAdding('')} />}
          </>
        )}
    </section>
  )
}

