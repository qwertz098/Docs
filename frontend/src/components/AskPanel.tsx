// Questions about one document or a selection, with follow-up questions (document.ask). The conversation lives in this
// browser tab only (sessionStorage, per set of documents); Docs keeps no conversation. Answers cite passages as [1], [2]:
// each number links to its document (and names the page when it is known).
import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, type AskTurn, type DocAskSource } from '../api'
import { Dialog } from './Dialog'
import { useMe } from '../lib/session'
import { toastError } from '../lib/toast'
import { t } from '../i18n'

type Entry = AskTurn & { sources?: DocAskSource[]; cut?: boolean; model?: string; none?: boolean }

const keyOf = (ids: string[]) => `docs.ask:${[...ids].sort().join(',')}`

function load(ids: string[]): Entry[] {
  try { return JSON.parse(sessionStorage.getItem(keyOf(ids)) ?? '[]') as Entry[] } catch { return [] }
}

/** An answer with its [n] marks as links to the sources they name. */
function Cited({ text, sources }: { text: string; sources: DocAskSource[] }) {
  const parts = text.split(/(\[\d+\])/g)
  return <>{parts.map((p, i) => {
    const m = /^\[(\d+)\]$/.exec(p)
    const s = m ? sources.find(x => x.n === Number(m[1])) : undefined
    return s ? <Link key={i} className="cite" to={`/documents/${s.id}`} title={`${s.title}${s.page ? ` · ${t('askPage', s.page)}` : ''}`}>{p}</Link> : <span key={i}>{p}</span>
  })}</>
}

export function AskPanel({ ids, title, onClose }: { ids: string[]; title: string; onClose: () => void }) {
  const [turns, setTurns] = useState<Entry[]>(() => load(ids))
  const [q, setQ] = useState('')
  const [busy, setBusy] = useState(false)
  const end = useRef<HTMLDivElement>(null)
  const ready = !!useMe()?.ask_ready
  useEffect(() => { try { sessionStorage.setItem(keyOf(ids), JSON.stringify(turns.slice(-40))) } catch { /* full: the conversation stays on screen */ } }, [ids, turns])
  useEffect(() => { end.current?.scrollIntoView?.({ block: 'end' }) }, [turns, busy])
  const send = async () => {
    const question = q.trim()
    if (!question || busy) return
    const history: AskTurn[] = turns.filter(x => !x.none).map(x => ({ role: x.role, text: x.text }))
    setTurns(x => [...x, { role: 'user', text: question }]); setQ(''); setBusy(true)
    try {
      const r = await api.askDocs(ids, question, history)
      setTurns(x => [...x, r.answer == null
        ? { role: 'assistant', text: t('askNoModel'), none: true, sources: r.sources }
        : { role: 'assistant', text: r.answer, sources: r.sources, cut: r.cut, model: r.model_name }])
    } catch (e) { toastError(e); setTurns(x => x.slice(0, -1)); setQ(question) } finally { setBusy(false) }
  }
  return (
    <Dialog label={t('askTitle')} onClose={onClose} className="ask-dlg">
      <div className="col" style={{ gap: 10 }} data-testid="ask-panel">
        <div className="row"><b className="grow ellipsis">✦ {t('askTitle')}</b>
          {turns.length > 0 && <button type="button" className="btn sm ghost" onClick={() => setTurns([])}>{t('askNew')}</button>}
          <button type="button" className="btn icon sm ghost" onClick={onClose} aria-label={t('close')}>✕</button>
        </div>
        <div className="small muted ellipsis" title={title}>{ids.length > 1 ? t('askAbout', ids.length) : title}</div>
        {!ready && <p className="small note" role="note" style={{ margin: 0 }}>{t('askNoModel')}</p>}
        <div className="ask-log col" aria-live="polite">
          {turns.length === 0 && <p className="small muted" style={{ margin: 0 }}>{t('askHint')}</p>}
          {turns.map((x, i) => (
            <div key={i} className={`ask-turn ${x.role}`}>
              {x.role === 'user' ? <div className="ask-q">{x.text}</div> : <>
                <div className="answer"><Cited text={x.text} sources={x.sources ?? []} /></div>
                {(x.sources?.length ?? 0) > 0 && !x.none && <div className="row small ask-sources" style={{ gap: 6 }}>
                  {x.sources!.filter(s => x.text.includes(`[${s.n}]`)).map(s => <Link key={s.n} className="chip" to={`/documents/${s.id}`}>[{s.n}] {s.title}{s.page ? ` · ${t('askPage', s.page)}` : ''}</Link>)}
                </div>}
                {x.cut && <div className="small muted">{t('askCut')}</div>}
                {x.model && <div className="small muted">✦ {x.model}</div>}
              </>}
            </div>
          ))}
          {busy && <div className="muted small" role="status">{t('processing')}</div>}
          <div ref={end} />
        </div>
        <form className="row" onSubmit={e => { e.preventDefault(); void send() }}>
          <input className="field grow" value={q} onChange={e => setQ(e.target.value)} placeholder={turns.length ? t('askFollowUp') : t('askPlaceholder')}
            aria-label={t('askPlaceholder')} maxLength={2000} data-autofocus />
          <button className="btn primary" disabled={busy || !q.trim()}>{t('askSend')}</button>
        </form>
      </div>
    </Dialog>
  )
}
