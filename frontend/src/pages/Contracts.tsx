// Contracts & accounts: one card per contract (account, loan, pension, insurance, savings, other) with its latest
// value and a small history line. The detail shows the history (values from documents: proposals to confirm),
// the documents of the contract and, for accounts, the payment matching. A second tab makes SEPA transfer files.
import { useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { fmtNumber, t, type Key } from '../i18n'
import { afterUndo, fmtDate, toast, useHidden } from '../ui'
import { Bookings, Transfers, type Account } from './Accounts'
import { DocTile } from './Documents'
import { HelpLink } from './Help'
import type { DocSummary } from '../api'

type Value = { id: string; at: string; label: string; value: number; state: string; document_id?: string | null }
type Contract = { id: string; kind: string; name: string; provider?: string | null; number?: string | null; iban?: string | null; account_id?: string | null
  amount?: number | null; interval?: string | null; start?: string | null; end?: string | null; notice_until?: string | null; note?: string | null
  latest?: Value | null; history: Value[]; proposals: number; documents: number; docs?: DocSummary[] }

const KINDS = ['account', 'loan', 'pension', 'insurance', 'savings', 'other'] as const
const ICON: Record<string, string> = { account: '🏦', loan: '🏠', pension: '🌱', insurance: '🛡', savings: '💰', other: '📄' }

async function call<T>(method: string, path: string, body?: unknown): Promise<T> {
  const r = await fetch(`/api/v1${path}`, { method, headers: body ? { 'Content-Type': 'application/json' } : undefined, body: body ? JSON.stringify(body) : undefined })
  if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail ?? r.statusText)
  return r.json()
}
const err = (e: unknown) => toast(`${t('error')}: ${(e as Error).message}`)
const money = (n: number) => fmtNumber(n, 2)

/** History as a line per label; points that are only proposed are drawn hollow. */
function Chart({ values, height = 140, mini = false }: { values: Value[]; height?: number; mini?: boolean }) {
  const pts = values.filter(v => v.state !== 'rejected')
  if (pts.length < 2) return null
  const labels = [...new Set(pts.map(v => v.label))]
  const xs = pts.map(v => new Date(v.at).getTime()), ys = pts.map(v => v.value)
  const [x0, x1] = [Math.min(...xs), Math.max(...xs)], [y0, y1] = [Math.min(...ys), Math.max(...ys)]
  const W = 600, H = height, pad = mini ? 4 : 24
  const X = (x: number) => pad + ((x - x0) / Math.max(1, x1 - x0)) * (W - 2 * pad)
  const Y = (y: number) => H - pad - ((y - y0) / Math.max(1e-9, y1 - y0 || 1)) * (H - 2 * pad)
  const colors = ['var(--accent)', '#A86400', '#2E7D32', '#6A1B9A']
  return (
    <svg viewBox={`0 0 ${W} ${H}`} className={mini ? 'spark' : 'chart'} role="img" aria-label={labels.join(', ')} preserveAspectRatio="none">
      {labels.map((l, i) => {
        const line = pts.filter(v => v.label === l).sort((a, b) => a.at.localeCompare(b.at))
        return (
          <g key={l}>
            <polyline fill="none" stroke={colors[i % colors.length]} strokeWidth={mini ? 3 : 2.5} vectorEffect="non-scaling-stroke"
              points={line.map(v => `${X(new Date(v.at).getTime())},${Y(v.value)}`).join(' ')} />
            {!mini && line.map(v => <circle key={v.id} cx={X(new Date(v.at).getTime())} cy={Y(v.value)} r={4} fill={v.state === 'confirmed' ? colors[i % colors.length] : 'var(--panel)'} stroke={colors[i % colors.length]} strokeWidth={2}><title>{`${l}: ${money(v.value)} (${fmtDate(v.at)})`}</title></circle>)}
          </g>
        )
      })}
    </svg>
  )
}

function ContractForm({ c, onSaved, onCancel }: { c: Partial<Contract>; onSaved: () => void; onCancel: () => void }) {
  const [x, setX] = useState<Partial<Contract>>({ kind: 'insurance', ...c })
  const f = (k: keyof Contract, label: string, type = 'text') => (
    <label className="f">{label}<input className="field" type={type} value={String(x[k] ?? '')} onChange={e => setX({ ...x, [k]: e.target.value || null })} /></label>
  )
  return (
    <form className="card col" style={{ gap: 10 }} onSubmit={async e => { e.preventDefault(); try { await call('POST', '/contracts', { ...x, amount: x.amount ? Number(String(x.amount).replace(',', '.')) : null }); toast(t('saved')); onSaved() } catch (z) { err(z) } }}>
      <div className="row">
        <select className="field" style={{ width: 200 }} value={x.kind} onChange={e => setX({ ...x, kind: e.target.value })} aria-label={t('type')}>
          {KINDS.map(k => <option key={k} value={k}>{ICON[k]} {t(`ck_${k}` as Key)}</option>)}
        </select>
        <input className="field grow" required value={x.name ?? ''} placeholder={t('name')} onChange={e => setX({ ...x, name: e.target.value })} aria-label={t('name')} />
      </div>
      <div className="kv">
        {f('provider', t('cProvider'))}
        {f('number', t('cNumber'))}
        {f('iban', 'IBAN')}
        {f('amount', t('cAmount'))}
        {f('start', t('cStart'), 'date')}
        {f('end', t('cEnd'), 'date')}
        {f('notice_until', t('cNotice'), 'date')}
      </div>
      <div className="small muted">{t('cNumberHint')}</div>
      <div className="row"><button className="btn primary">{t('save')}</button><button type="button" className="btn ghost" onClick={onCancel}>{t('back')}</button></div>
    </form>
  )
}

function Detail({ id, accounts, onChanged }: { id: string; accounts: Account[]; onChanged: () => void }) {
  const [c, setC] = useState<Contract | null>(null)
  const [edit, setEdit] = useState(false)
  const [add, setAdd] = useState({ at: '', label: '', value: '' })
  const load = async () => setC(await call<Contract>('GET', `/contracts/${id}`))
  useEffect(() => { load().catch(err) }, [id])
  if (!c) return null
  const acc = accounts.find(a => a.id === c.account_id)
  const decide = async (v: Value, accept: boolean) => { try { await call('POST', `/contract-values/${v.id}/decide`, { id: v.id, accept }); load(); onChanged() } catch (e) { err(e) } }
  const props = c.history.filter(v => v.state === 'proposed')
  return (
    <div className="col" style={{ gap: 14 }}>
      {edit ? <ContractForm c={c} onSaved={() => { setEdit(false); load(); onChanged() }} onCancel={() => setEdit(false)} /> : (
        <div className="card col" style={{ gap: 8 }}>
          <div className="row"><b className="grow" style={{ fontSize: 18 }}>{ICON[c.kind]} {c.name}</b><button className="btn sm" onClick={() => setEdit(true)}>{t('edit')}</button></div>
          <div className="small muted">{[t(`ck_${c.kind}` as Key), c.provider, c.number, c.iban].filter(Boolean).join(' · ')}</div>
          <div className="row small" style={{ gap: 16 }}>
            {c.amount != null && <span>{t('cAmount')}: <b>{money(c.amount)} EUR</b></span>}
            {c.start && <span>{t('cStart')}: {fmtDate(c.start)}</span>}
            {c.end && <span>{t('cEnd')}: {fmtDate(c.end)}</span>}
            {c.notice_until && <span className="warn">{t('cNotice')}: {fmtDate(c.notice_until)}</span>}
          </div>
        </div>
      )}
      <div className="card col" style={{ gap: 10 }}>
        <div className="row"><b className="grow">{t('cHistory')}</b>{c.latest && <span className="small muted">{c.latest.label}: <b>{money(c.latest.value)} EUR</b> · {fmtDate(c.latest.at)}</span>}</div>
        <Chart values={c.history} />
        {props.map(v => (
          <div key={v.id} className="proposal open">
            <div className="row" style={{ gap: 8 }}>
              <span className="small muted">{t('bankProposal')}</span>
              <span className="grow">{v.label}: <b>{money(v.value)} EUR</b> · {fmtDate(v.at)} {v.document_id && <Link to={`/documents/${v.document_id}`} className="small">({t('cSource')})</Link>}</span>
              <button className="btn sm primary" onClick={() => decide(v, true)}>{t('accept')}</button>
              <button className="btn sm" onClick={() => decide(v, false)}>{t('reject')}</button>
            </div>
          </div>
        ))}
        {c.history.filter(v => v.state === 'confirmed').slice().reverse().slice(0, 12).map(v => (
          <div key={v.id} className="row small"><span className="mono muted" style={{ width: 90 }}>{fmtDate(v.at)}</span><span className="grow">{v.label}</span><b className="mono">{money(v.value)}</b>{v.document_id && <Link to={`/documents/${v.document_id}`}>↗</Link>}</div>
        ))}
        <form className="row" onSubmit={async e => { e.preventDefault(); if (!add.at || !add.value) return; try { await call('POST', `/contracts/${c.id}/values`, { id: c.id, at: add.at, label: add.label || (c.latest?.label ?? t('cValue')), value: Number(add.value.replace(',', '.')) }); setAdd({ at: '', label: '', value: '' }); load(); onChanged() } catch (z) { err(z) } }}>
          <input className="field" type="date" style={{ width: 160 }} value={add.at} onChange={e => setAdd({ ...add, at: e.target.value })} aria-label={t('date')} />
          <input className="field" style={{ width: 200 }} value={add.label} placeholder={c.latest?.label ?? t('cValue')} onChange={e => setAdd({ ...add, label: e.target.value })} aria-label={t('cValue')} />
          <input className="field mono" style={{ width: 120 }} value={add.value} placeholder="0,00" onChange={e => setAdd({ ...add, value: e.target.value })} aria-label={t('amount')} />
          <button className="btn sm">+ {t('cAddValue')}</button>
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
}

export function ContractsPage() {
  const hidden = useHidden()
  const [params, setParams] = useSearchParams()
  const [items, setItems] = useState<Contract[]>([])
  const [accounts, setAccounts] = useState<Account[]>([])
  const [adding, setAdding] = useState<'' | 'contract' | 'account'>('')
  const [nu, setNu] = useState({ name: '', iban: '', holder: '' })
  const tab = params.get('tab') ?? 'contracts', sel = params.get('contract')
  const load = async () => {
    const [a, b] = await Promise.all([call<{ items: Contract[] }>('GET', '/contracts'), call<{ items: Account[] }>('GET', '/accounts')])
    setItems(a.items); setAccounts(b.items)
  }
  useEffect(() => { load().catch(err) }, [])
  const open = (id: string | null) => setParams(p => { const q = new URLSearchParams(p); if (id) q.set('contract', id); else q.delete('contract'); return q })
  const importInto = async (acc: Account, file: File) => {
    const form = new FormData(); form.append('file', file, file.name)
    const r = await fetch(`/api/v1/accounts/${acc.id}/import`, { method: 'POST', body: form })
    const j = await r.json()
    if (!r.ok) return toast(`${t('error')}: ${j.detail}`)
    toast(t('bankImported', j.new, j.duplicates, j.proposals)); load()
  }
  const current = items.find(c => c.id === sel)
  const acc = current ? accounts.find(a => a.id === current.account_id) : undefined
  return (
    <section className="col" style={{ gap: 16 }}>
      <div className="page-head">
        <h1 className="row" style={{ gap: 8 }}>{t('contractsNav')} <HelpLink topic="accounts" /></h1>
        <div className="row">
          <button className={`btn ${tab === 'contracts' ? 'primary' : 'ghost'}`} onClick={() => setParams({})}>{t('contractsNav')}</button>
          <button className={`btn ${tab === 'transfer' ? 'primary' : 'ghost'}`} onClick={() => setParams({ tab: 'transfer' })}>{t('bankTransfer')}</button>
        </div>
      </div>
      {tab === 'transfer' ? <Transfers accounts={accounts} /> : current ? (
        <>
          <div className="row">
            <button className="btn sm ghost" onClick={() => open(null)}>← {t('contractsNav')}</button>
            <div className="grow" />
            {acc && <label className="btn sm primary">⬆ {t('bankImport')}<input type="file" hidden accept=".xml,.sta,.mt940,.940,.csv,.txt" onChange={e => { const f = e.target.files?.[0]; if (f) importInto(acc, f); e.target.value = '' }} /></label>}
            <button className="btn sm ghost danger" onClick={() => { const c = current; open(null); afterUndo(t('removedToast', c.name), c.id, async () => { await call('DELETE', `/contracts/${c.id}`); load() }) }}>{t('remove')}</button>
          </div>
          <Detail id={current.id} accounts={accounts} onChanged={load} />
        </>
      ) : (
        <>
          {KINDS.filter(k => items.some(c => c.kind === k)).map(k => (
            <div key={k} className="col" style={{ gap: 8 }}>
              <div className="small muted">{ICON[k]} {t(`ck_${k}s` as Key)}</div>
              <div className="acc-grid">
                {items.filter(c => c.kind === k && !hidden.has(c.id)).map(c => (
                  <button key={c.id} className="card acc" onClick={() => open(c.id)}>
                    <div className="row" style={{ flexWrap: 'nowrap' }}><b className="grow ellipsis">{c.name}</b>{c.proposals > 0 && <span className="chip small warn">{c.proposals}</span>}</div>
                    <span className="small muted ellipsis">{[c.provider, c.number || c.iban].filter(Boolean).join(' · ') || ' '}</span>
                    <Chart values={c.history} height={40} mini />
                    <span className="balance">{c.latest ? `${money(c.latest.value)} EUR` : '—'}</span>
                    <span className="small muted">{c.latest ? `${c.latest.label} · ${fmtDate(c.latest.at)}` : t('cNoValue')}{c.notice_until ? ` · ${t('cNotice')} ${fmtDate(c.notice_until)}` : ''}</span>
                  </button>
                ))}
              </div>
            </div>
          ))}
          {!items.length && <p className="muted">{t('cEmpty')}</p>}
          <div className="row">
            <button className="btn" onClick={() => setAdding(adding === 'contract' ? '' : 'contract')}>+ {t('cNew')}</button>
            <button className="btn" onClick={() => setAdding(adding === 'account' ? '' : 'account')}>+ {t('bankNewAccount')}</button>
          </div>
          {adding === 'contract' && <ContractForm c={{}} onSaved={() => { setAdding(''); load() }} onCancel={() => setAdding('')} />}
          {adding === 'account' && (
            <form className="card col" style={{ gap: 6, maxWidth: 420 }} onSubmit={async e => { e.preventDefault(); try { await call('POST', '/accounts', nu); setNu({ name: '', iban: '', holder: '' }); setAdding(''); load() } catch (x) { err(x) } }}>
              <input className="field" autoFocus value={nu.name} onChange={e => setNu({ ...nu, name: e.target.value })} placeholder={t('bankAccountName')} aria-label={t('name')} />
              <input className="field mono" value={nu.iban} onChange={e => setNu({ ...nu, iban: e.target.value })} placeholder="IBAN" aria-label="IBAN" />
              <input className="field" value={nu.holder} onChange={e => setNu({ ...nu, holder: e.target.value })} placeholder={t('bankHolder')} aria-label={t('bankHolder')} />
              <div className="row"><button className="btn sm primary">{t('create')}</button></div>
            </form>
          )}
        </>
      )}
    </section>
  )
}
