// Administration › AI: a model service per job (tagging/questions, AI text recognition, semantic search), and the agent
// (subscription) with a small terminal for its fixed commands: install, sign in (type the code), sign out, status.
import { useEffect, useRef, useState } from 'react'
import { Load } from '../components/Load'
import { http } from '../lib/http'
import { isExternal } from '../lib/net'
import { useBusy, useLoad, usePoll } from '../lib/hooks'
import { toast } from '../lib/toast'
import { t, tMaybe, type Key } from '../i18n'
import { differs, useUnsaved } from '../lib/unsaved'

type Job = { job: string; protocol: string; url: string; model: string; has_key: boolean; external: boolean; external_ok: boolean; ready: boolean; source: string; preset: string; agent: string; agent_mcp: boolean; agent_ocr: string }
type Preset = { label: string; protocol: string; url: string | Record<string, string>; model: Record<string, string>; models?: string[]; jobs?: string[] }
type AgentInfo = { agent: string; agents: Record<string, { label: string; models: string[]; installed: boolean }>; node: boolean; installed: boolean; version?: string | null; terminal: Term; isolated?: boolean; reachable?: boolean
  restricted?: boolean; restriction_note?: string; restriction_detail?: string }

/** Why Docs cannot confirm that the agent in use has only Docs' tools (agent_proc.check), in words. */
function restrictionReason(note: string, detail: string): string {
  switch (note) {
    case 'version': return t('agentRestrictionVersion', detail || '?')
    case 'tools': return t('agentRestrictionTools', detail)
    case 'mode': return t('agentRestrictionMode', detail)
    case 'custom': return t('agentRestrictionCustom', detail)
    case 'requirements': return t('agentRestrictionRequirements')
    default: return t('agentRestrictionCheckFailed')
  }
}
type Term = { action: string; running: boolean; output: string }

const call = <T,>(method: string, path: string, body?: unknown): Promise<T> => (method === 'GET' ? http.get<T>(path) : http.post<T>(path, body))

const JOB_LABEL: Record<string, Key> = { chat: 'aiChat', ask: 'aiAsk', reply: 'rpAiJob', ocr: 'aiOcr', embed: 'aiEmbed' }
const LIKE_CHAT = ['ask', 'reply']  // without settings of their own they use the suggestions' model
const urlOf = (p: Preset, job: string) => (typeof p.url === 'string' ? p.url : p.url[job] ?? p.url[LIKE_CHAT.includes(job) ? 'chat' : job] ?? '')

/** Terminal text with links made clickable (the login page of the agent). */
function TermText({ text }: { text: string }) {
  /* eslint-disable no-control-regex -- terminal output: escape sequences are removed on purpose */
  const clean = text
    .replace(/\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)/g, '')   // OSC (links, titles)
    .replace(/\x1b\[[0-9;?<>=]*[A-Za-z~]/g, '')             // CSI (colours, cursor)
    .replace(/\x1b[()][A-Za-z0-9]|\x1b[78=>]/g, '')          // charset, save/restore cursor
    .replace(/\r(?!\n)/g, '\n')
  /* eslint-enable no-control-regex */
  const parts = clean.split(/(https?:\/\/[^\s"'<>]+)/g)
  return <>{parts.map((p, i) => (p.startsWith('http') ? <a key={i} href={p} target="_blank" rel="noreferrer noopener">{p}</a> : <span key={i}>{p}</span>))}</>
}

function JobCard({ job, presets, agents, onSaved }: { job: Job; presets: Record<string, Preset>; agents: AgentInfo | null; onSaved: () => void }) {
  const [x, setX] = useState({ ...job, api_key: '' as string | null })
  const editable = (v: Record<string, unknown>) => ({ preset: v.preset, protocol: v.protocol, url: v.url, model: v.model, external_ok: v.external_ok, agent: v.agent, agent_mcp: v.agent_mcp, agent_ocr: v.agent_ocr })
  useUnsaved(!!x.api_key || differs(editable(x), editable(job)))
  const usable = Object.entries(presets).filter(([, p]) => !p.jobs || p.jobs.includes(job.job)).filter(([k, p]) => !(job.job === 'embed' && p.protocol === 'anthropic') || k === 'custom')
  const pick = (k: string) => {
    const p = presets[k]
    setX({ ...x, preset: k, protocol: p.protocol, url: p.protocol === 'agent' ? '' : urlOf(p, job.job), model: p.model[job.job] ?? p.model[LIKE_CHAT.includes(job.job) ? 'chat' : job.job] ?? '', external_ok: false })
  }
  const [busy, run] = useBusy()
  const save = (reset = false) => run(async () => {
    await call('POST', '/ai', { job: job.job, preset: x.preset, protocol: x.protocol, url: x.url, model: x.model, api_key: x.api_key || null, external_ok: x.external_ok, agent: x.agent || 'claude', agent_mcp: x.agent_mcp, agent_ocr: x.agent_ocr || 'weak', reset })
    onSaved()
  }, t('saved'))
  const test = () => run(async () => { const r = await call<{ ok: boolean; message: string }>('POST', '/ai/test', { job: job.job }); toast(`${r.ok ? '✓' : '✗'} ${r.message}`) })
  const ext = x.protocol === 'agent' || (!!x.url && isExternal(x.url))  // the server's rule (ai.is_external)
  const models = presets[x.preset]?.models ?? (x.protocol === 'agent' ? agents?.agents[x.agent || 'claude']?.models : undefined)
  return (
    <div className="card col" style={{ gap: 10 }}>
      <div className="row">
        <b className="grow">{t(JOB_LABEL[job.job])}</b>
        <span className={`chip ${job.ready ? '' : 'warn'}`}>{job.ready ? t('aiReady') : t('aiOff')}</span>
        {job.source !== 'off' && <span className="chip small">{job.source === 'compose' ? 'Compose' : job.source === 'chat' ? t('aiLikeChat') : t('settings')}</span>}
      </div>
      <div className="row">
        <select className="field long" style={{ width: 280 }} value={x.preset} onChange={e => pick(e.target.value)} aria-label={t('aiProvider')}>
          <option value="">{t('aiProvider')}…</option>
          {usable.map(([k, p]) => <option key={k} value={k}>{tMaybe(`revPreset_${k}`) ?? p.label}</option>)}
        </select>
        {x.protocol !== 'agent' && <select className="field long" style={{ width: 170 }} value={x.protocol} onChange={e => setX({ ...x, protocol: e.target.value })} aria-label={t('aiProtocol')}>
          <option value="openai">{t('aiOpenAiCompatible')}</option>
          {job.job !== 'embed' && <option value="anthropic">Anthropic</option>}
        </select>}
        {x.protocol === 'agent' && agents && <select className="field" style={{ width: 240 }} value={x.agent || 'claude'} onChange={e => setX({ ...x, agent: e.target.value })} aria-label={t('aiAgent')}>
          {Object.entries(agents.agents).map(([k, a]) => <option key={k} value={k}>{a.label}{a.installed ? '' : ` (${t('aiNotInstalled')})`}</option>)}
        </select>}
      </div>
      {x.protocol !== 'agent' && (
        <div className="row">
          <input className="field grow mono" style={{ minWidth: 240 }} value={x.url} placeholder="https://… /v1" onChange={e => setX({ ...x, url: e.target.value, external_ok: false })} aria-label={t('url')} />
          <input className="field" style={{ width: 220 }} list={`models-${job.job}`} value={x.model} placeholder={t('aiModel')} onChange={e => setX({ ...x, model: e.target.value })} aria-label={t('aiModel')} />
          <input className="field" style={{ width: 220 }} type="password" autoComplete="off" value={x.api_key ?? ''} placeholder={job.has_key ? `${t('aiKey')} (${t('passwordKeep')})` : t('aiKey')} onChange={e => setX({ ...x, api_key: e.target.value })} aria-label={t('aiKey')} />
        </div>
      )}
      {x.protocol === 'agent' && (
        <div className="row">
          <input className="field" style={{ width: 220 }} list={`models-${job.job}`} value={x.model} placeholder={`${t('aiModel')} (${t('aiAgentDefault')})`} onChange={e => setX({ ...x, model: e.target.value })} aria-label={t('aiModel')} />
          {job.job === 'ocr'
            ? <select className="field long" style={{ width: 360 }} value={x.agent_ocr || 'weak'} onChange={e => setX({ ...x, agent_ocr: e.target.value })} aria-label={t('aiOcr')}>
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
        <button className="btn primary" disabled={busy} onClick={() => save()}>{t('save')}</button>
        <button className="btn" disabled={busy} onClick={test}>{t('test')}</button>
        {job.source === 'settings' && <button className="btn ghost" disabled={busy} onClick={() => save(true)}>{LIKE_CHAT.includes(job.job) ? t('aiLikeChat') : t('aiBackToCompose')}</button>}
      </div>
    </div>
  )
}

function AgentCard({ info, reload }: { info: AgentInfo; reload: () => void }) {
  const [term, setTerm] = useState<Term>(info.terminal)
  const [agent, setAgent] = useState(info.agent in info.agents ? info.agent : 'claude')
  const [input, setInput] = useState('')
  const box = useRef<HTMLPreElement>(null)
  usePoll(term.running, async () => {
    const x = await call<Term>('GET', '/agent/terminal')
    setTerm(x)
    if (!x.running) { reload(); return false }
  }, 700)
  useEffect(() => { box.current?.scrollTo(0, box.current.scrollHeight) }, [term.output])
  const [, exec] = useBusy()
  const run = (action: string) => exec(async () => { const r = await call<AgentInfo>('POST', '/agent/action', { agent, action }); setTerm(r.terminal) })
  const send = () => { if (input) exec(async () => { setTerm(await call<Term>('POST', '/agent/input', { text: input })); setInput('') }) }
  const a = info.agents[agent]
  return (
    <div className="card col" style={{ gap: 10 }}>
      <div className="row">
        <b className="grow">{t('aiAgent')}</b>
        <span className={`chip ${a?.installed ? '' : 'warn'}`}>{a?.installed ? (agent === info.agent && info.version ? info.version : t('aiInstalled')) : t('aiNotInstalled')}</span>
        <select className="field long" style={{ width: 260 }} value={agent} onChange={e => setAgent(e.target.value)} aria-label={t('aiAgent')}>
          {Object.entries(info.agents).map(([k, x]) => <option key={k} value={k}>{x.label}</option>)}
        </select>
      </div>
      <p className="small muted" style={{ margin: 0 }}>{t('aiAgentHint')}</p>
      {info.reachable === false
        ? <p className="small warn" role="alert" style={{ margin: 0 }}>{t('agentContainerDown')}</p>
        : !info.node && <p className="small warn" style={{ margin: 0 }}>{t('aiNoNode')} <a href="https://nodejs.org/" target="_blank" rel="noreferrer">nodejs.org ↗</a></p>}
      {info.isolated === false
        ? <div className="small warnbox" role="alert">⚠ {t('agentInProcess')}</div>
        : <p className="small muted" style={{ margin: 0 }}>{t('agentIsolatedHint')}</p>}
      {info.installed && info.reachable !== false && info.restricted !== undefined && (info.restricted
        ? <p className="small muted" style={{ margin: 0 }}>{t('agentRestricted')}</p>
        : <div className="small warnbox" role="alert">⚠ {t('agentRestrictionWarn', restrictionReason(info.restriction_note ?? '', info.restriction_detail ?? ''))}</div>)}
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
              <button type="button" className="btn icon ghost" aria-label={t('aiEnter')} onClick={() => exec(async () => setTerm(await call<Term>('POST', '/agent/input', { text: '' })))}>⏎</button>
            </form>
          )}
        </div>
      )}
    </div>
  )
}

export function AiPage() {
  const state = useLoad(async () => {
    const r = await call<{ jobs: Job[]; presets: Record<string, Preset> }>('GET', '/ai')
    const agent = await call<AgentInfo>('GET', '/agent').catch(() => null)
    return { ...r, agent }
  }, [])
  return (
    <div className="col" style={{ gap: 14 }}>
      <p className="small muted" style={{ margin: 0 }}>{t('aiHint')}</p>
      <Load state={state}>{({ jobs, presets, agent }) => <>
        {jobs.map(j => <JobCard key={j.job + j.source + j.url + j.model + j.agent} job={j} presets={presets} agents={agent} onSaved={state.reload} />)}
        {agent && <AgentCard info={agent} reload={state.reload} />}
      </>}</Load>
      <SkillCard />
    </div>
  )
}

/** The skill for AI agents (skills/docs): the ZIP for Claude or Claude Code; MCP clients get it as resources and a prompt. */
function SkillCard() {
  return (
    <div className="card col" style={{ gap: 10 }}>
      <b>{t('aiSkill')}</b>
      <p className="small muted" style={{ margin: 0 }}>{t('aiSkillHint')}</p>
      <div className="row"><a className="btn" href="/api/v1/agent/skill.zip" download>⤓ {t('aiSkillDownload')}</a></div>
    </div>
  )
}
