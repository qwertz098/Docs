// Settings › AI: a model service per job (tagging/questions, AI text recognition, semantic search), and the agent
// (subscription) with a small terminal for its fixed commands: install, sign in (type the code), sign out, status.
import { useEffect, useRef, useState } from 'react'
import { t, type Key } from '../i18n'
import { toast } from '../ui'

type Job = { job: string; protocol: string; url: string; model: string; has_key: boolean; external: boolean; external_ok: boolean; ready: boolean; source: string; preset: string; agent: string; agent_mcp: boolean; agent_ocr: string }
type Preset = { label: string; protocol: string; url: string | Record<string, string>; model: Record<string, string>; models?: string[]; jobs?: string[] }
type AgentInfo = { agent: string; agents: Record<string, { label: string; models: string[]; installed: boolean }>; node: boolean; installed: boolean; version?: string | null; terminal: Term }
type Term = { action: string; running: boolean; output: string }

async function call<T>(method: string, path: string, body?: unknown): Promise<T> {
  const r = await fetch(`/api/v1${path}`, { method, headers: body ? { 'Content-Type': 'application/json' } : undefined, body: body ? JSON.stringify(body) : undefined })
  if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail ?? r.statusText)
  return r.json()
}

const JOB_LABEL: Record<string, Key> = { chat: 'aiChat', ask: 'aiAsk', ocr: 'aiOcr', embed: 'aiEmbed' }
const urlOf = (p: Preset, job: string) => (typeof p.url === 'string' ? p.url : p.url[job] ?? p.url[job === 'ask' ? 'chat' : job] ?? '')

/** Terminal text with links made clickable (the login page of the agent). */
function TermText({ text }: { text: string }) {
  const clean = text
    .replace(/\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)/g, '')   // OSC (links, titles)
    .replace(/\x1b\[[0-9;?<>=]*[A-Za-z~]/g, '')             // CSI (colours, cursor)
    .replace(/\x1b[()][A-Za-z0-9]|\x1b[78=>]/g, '')          // charset, save/restore cursor
    .replace(/\r(?!\n)/g, '\n')
  const parts = clean.split(/(https?:\/\/[^\s"'<>]+)/g)
  return <>{parts.map((p, i) => (p.startsWith('http') ? <a key={i} href={p} target="_blank" rel="noreferrer noopener">{p}</a> : <span key={i}>{p}</span>))}</>
}

function JobCard({ job, presets, agents, onSaved }: { job: Job; presets: Record<string, Preset>; agents: AgentInfo | null; onSaved: () => void }) {
  const [x, setX] = useState({ ...job, api_key: '' as string | null })
  const usable = Object.entries(presets).filter(([, p]) => !p.jobs || p.jobs.includes(job.job)).filter(([k, p]) => !(job.job === 'embed' && p.protocol === 'anthropic') || k === 'custom')
  const pick = (k: string) => {
    const p = presets[k]
    setX({ ...x, preset: k, protocol: p.protocol, url: p.protocol === 'agent' ? '' : urlOf(p, job.job), model: p.model[job.job] ?? p.model[job.job === 'ask' ? 'chat' : job.job] ?? '', external_ok: false })
  }
  const save = async (reset = false) => {
    try {
      await call('POST', '/ai', { job: job.job, preset: x.preset, protocol: x.protocol, url: x.url, model: x.model, api_key: x.api_key || null, external_ok: x.external_ok, agent: x.agent || 'claude', agent_mcp: x.agent_mcp, agent_ocr: x.agent_ocr || 'weak', reset })
      toast(t('saved')); onSaved()
    } catch (e) { toast(`${t('error')}: ${(e as Error).message}`) }
  }
  const test = async () => { const r = await call<{ ok: boolean; message: string }>('POST', '/ai/test', { job: job.job }); toast(`${r.ok ? '✓' : '✗'} ${r.message}`) }
  const ext = x.protocol === 'agent' || (x.url && !/^https?:\/\/(localhost|127\.|10\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.|[^./:]+(:|\/|$)|[^/]+\.(local|lan|internal)(:|\/|$))/.test(x.url))
  const models = presets[x.preset]?.models ?? (x.protocol === 'agent' ? agents?.agents[x.agent || 'claude']?.models : undefined)
  return (
    <div className="card col" style={{ gap: 10 }}>
      <div className="row">
        <b className="grow">{t(JOB_LABEL[job.job])}</b>
        <span className={`chip ${job.ready ? '' : 'warn'}`}>{job.ready ? t('aiReady') : t('aiOff')}</span>
        {job.source !== 'off' && <span className="chip small">{job.source === 'compose' ? 'Compose' : job.source === 'chat' ? t('aiLikeChat') : t('settings')}</span>}
      </div>
      <div className="row">
        <select className="field" style={{ width: 280 }} value={x.preset} onChange={e => pick(e.target.value)} aria-label={t('aiProvider')}>
          <option value="">{t('aiProvider')}…</option>
          {usable.map(([k, p]) => <option key={k} value={k}>{p.label}</option>)}
        </select>
        {x.protocol !== 'agent' && <select className="field" style={{ width: 170 }} value={x.protocol} onChange={e => setX({ ...x, protocol: e.target.value })} aria-label="protocol">
          <option value="openai">OpenAI-kompatibel</option>
          {job.job !== 'embed' && <option value="anthropic">Anthropic</option>}
        </select>}
        {x.protocol === 'agent' && agents && <select className="field" style={{ width: 240 }} value={x.agent || 'claude'} onChange={e => setX({ ...x, agent: e.target.value })} aria-label={t('aiAgent')}>
          {Object.entries(agents.agents).map(([k, a]) => <option key={k} value={k}>{a.label}{a.installed ? '' : ` (${t('aiNotInstalled')})`}</option>)}
        </select>}
      </div>
      {x.protocol !== 'agent' && (
        <div className="row">
          <input className="field grow mono" style={{ minWidth: 240 }} value={x.url} placeholder="https://… /v1" onChange={e => setX({ ...x, url: e.target.value, external_ok: false })} aria-label="URL" />
          <input className="field" style={{ width: 220 }} list={`models-${job.job}`} value={x.model} placeholder={t('aiModel')} onChange={e => setX({ ...x, model: e.target.value })} aria-label={t('aiModel')} />
          <input className="field" style={{ width: 220 }} type="password" autoComplete="off" value={x.api_key ?? ''} placeholder={job.has_key ? `${t('aiKey')} (${t('passwordKeep')})` : t('aiKey')} onChange={e => setX({ ...x, api_key: e.target.value })} aria-label={t('aiKey')} />
        </div>
      )}
      {x.protocol === 'agent' && (
        <div className="row">
          <input className="field" style={{ width: 220 }} list={`models-${job.job}`} value={x.model} placeholder={`${t('aiModel')} (${t('aiAgentDefault')})`} onChange={e => setX({ ...x, model: e.target.value })} aria-label={t('aiModel')} />
          {job.job === 'ocr'
            ? <select className="field" style={{ width: 360 }} value={x.agent_ocr || 'weak'} onChange={e => setX({ ...x, agent_ocr: e.target.value })} aria-label={t('aiOcr')}>
                <option value="weak">{t('aiOcrWeak')}</option>
                <option value="always">{t('aiOcrAlways')}</option>
              </select>
            : <label className="row small"><input type="checkbox" checked={x.agent_mcp} onChange={e => setX({ ...x, agent_mcp: e.target.checked })} />{t('aiAgentMcp')}</label>}
        </div>
      )}
      <datalist id={`models-${job.job}`}>{(models ?? []).filter(Boolean).map(m => <option key={m} value={m} />)}</datalist>
      {ext && (
        <label className="row small warnbox" style={{ alignItems: 'flex-start' }}>
          <input type="checkbox" checked={x.external_ok} onChange={e => setX({ ...x, external_ok: e.target.checked })} />
          <span>{t('aiExternalOk')}</span>
        </label>
      )}
      <div className="row">
        <button className="btn primary" onClick={() => save()}>{t('save')}</button>
        <button className="btn" onClick={test}>{t('test')}</button>
        {job.source === 'settings' && <button className="btn ghost" onClick={() => save(true)}>{job.job === 'ask' ? t('aiLikeChat') : t('aiBackToCompose')}</button>}
      </div>
    </div>
  )
}

function AgentCard({ info, reload }: { info: AgentInfo; reload: () => void }) {
  const [term, setTerm] = useState<Term>(info.terminal)
  const [agent, setAgent] = useState(info.agent in info.agents ? info.agent : 'claude')
  const [input, setInput] = useState('')
  const box = useRef<HTMLPreElement>(null)
  useEffect(() => {
    if (!term.running) return
    const id = setInterval(async () => {
      const x = await call<Term>('GET', '/agent/terminal')
      setTerm(x)
      if (!x.running) { clearInterval(id); reload() }
    }, 700)
    return () => clearInterval(id)
  }, [term.running])
  useEffect(() => { box.current?.scrollTo(0, box.current.scrollHeight) }, [term.output])
  const run = async (action: string) => { try { const r = await call<AgentInfo>('POST', '/agent/action', { agent, action }); setTerm(r.terminal) } catch (e) { toast(`${t('error')}: ${(e as Error).message}`) } }
  const send = async () => { if (!input) return; try { setTerm(await call<Term>('POST', '/agent/input', { text: input })); setInput('') } catch (e) { toast(`${t('error')}: ${(e as Error).message}`) } }
  const a = info.agents[agent]
  return (
    <div className="card col" style={{ gap: 10 }}>
      <div className="row">
        <b className="grow">{t('aiAgent')}</b>
        <select className="field" style={{ width: 260 }} value={agent} onChange={e => setAgent(e.target.value)} aria-label={t('aiAgent')}>
          {Object.entries(info.agents).map(([k, x]) => <option key={k} value={k}>{x.label}</option>)}
        </select>
        <span className={`chip ${a?.installed ? '' : 'warn'}`}>{a?.installed ? (agent === info.agent && info.version ? info.version : t('aiInstalled')) : t('aiNotInstalled')}</span>
      </div>
      <p className="small muted" style={{ margin: 0 }}>{t('aiAgentHint')}</p>
      {!info.node && <p className="small warn" style={{ margin: 0 }}>{t('aiNoNode')}</p>}
      <div className="row">
        <button className="btn" disabled={!info.node || term.running} onClick={() => run('install')}>⬇ {a?.installed ? t('aiUpdate') : t('aiInstall')}</button>
        <button className="btn primary" disabled={!a?.installed || term.running} onClick={() => run('login')}>🔑 {t('aiLogin')}</button>
        <button className="btn" disabled={!a?.installed || term.running} onClick={() => run('status')}>{t('aiStatus')}</button>
        <button className="btn ghost" disabled={!a?.installed || term.running} onClick={() => run('logout')}>{t('aiLogout')}</button>
        {term.running && <button className="btn ghost danger" onClick={() => run('stop')}>■ {t('aiStop')}</button>}
      </div>
      {(term.output || term.running) && (
        <div className="col" style={{ gap: 6 }}>
          <pre ref={box} className="term" aria-live="polite"><TermText text={term.output} /></pre>
          {term.running && (
            <form className="row" onSubmit={e => { e.preventDefault(); send() }}>
              <input className="field grow mono" value={input} onChange={e => setInput(e.target.value)} placeholder={t('aiTermInput')} aria-label={t('aiTermInput')} autoComplete="off" />
              <button className="btn">{t('aiSend')}</button>
              <button type="button" className="btn ghost" onClick={async () => setTerm(await call<Term>('POST', '/agent/input', { text: '' }))}>⏎</button>
            </form>
          )}
        </div>
      )}
    </div>
  )
}

export function AiPage() {
  const [jobs, setJobs] = useState<Job[]>([])
  const [presets, setPresets] = useState<Record<string, Preset>>({})
  const [agent, setAgent] = useState<AgentInfo | null>(null)
  const load = async () => {
    const r = await call<{ jobs: Job[]; presets: Record<string, Preset> }>('GET', '/ai')
    setJobs(r.jobs); setPresets(r.presets)
    setAgent(await call<AgentInfo>('GET', '/agent').catch(() => null))
  }
  useEffect(() => { load().catch(e => toast(String(e))) }, [])
  return (
    <div className="col" style={{ gap: 14 }}>
      <p className="small muted" style={{ margin: 0 }}>{t('aiHint')}</p>
      {jobs.map(j => <JobCard key={j.job + j.source + j.url + j.model + j.agent} job={j} presets={presets} agents={agent} onSaved={load} />)}
      {agent && <AgentCard info={agent} reload={load} />}
    </div>
  )
}
