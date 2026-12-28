// The search field of the top bar. Prefixes (tag:, korrespondent:, art:, jahr:, bereich:, feld:, asn:) are completed
// under the field: an empty field shows them as the search help, a word that starts like one offers it, and after the
// colon the values come from the server (search.terms, only what the person may use). Arrow keys, Enter or Tab take
// a suggestion, Escape closes. The AI symbol at the right is shown only when a question would get an answer from the
// language model (GET /me ask_ready); a click asks the text as a question (the documents page answers).
import { useId, useRef, useState } from 'react'
import { flushSync } from 'react-dom'
import { Link, useLocation, useNavigate, useSearchParams } from 'react-router-dom'
import { http } from '../lib/http'
import { useMe } from '../lib/session'
import { PREFIXES, prefixesFor, replaceToken, shownWord, tokenAt, valueInsert, type Token } from '../lib/searchprefix'
import { getLang, t, type Key } from '../i18n'

type Item = { label: string; hint?: string; insert: string }
const HINT: Record<string, Key> = { tag: 'spTag', correspondent: 'spCorrespondent', type: 'spType', year: 'spYear', space: 'spSpace', field: 'spField', asn: 'spAsn' }

export function SearchBox() {
  const nav = useNavigate()
  const [params] = useSearchParams()
  const [q, setQ] = useState(params.get('q') ?? '')
  const [items, setItems] = useState<Item[]>([])
  const [open, setOpen] = useState(false)
  const [active, setActive] = useState(-1)
  const [tok, setTok] = useState<Token | null>(null)
  const ai = !!useMe()?.ask_ready
  const input = useRef<HTMLInputElement>(null)
  const list = useId()
  const seq = useRef(0)
  const timer = useRef(0)
  // a search while the documents of an app are open stays with them
  const app = useLocation().pathname === '/documents' ? params.get('app') : null
  const ask = () => { if (q.trim()) nav(`/documents?q=${encodeURIComponent(q)}&ask=1`); else input.current?.focus() }

  // what to offer for the text and caret
  const refresh = (text: string, caret: number) => {
    const at = tokenAt(text, caret)
    setTok(at)
    setActive(-1)
    const n = ++seq.current
    window.clearTimeout(timer.current)
    if (!text.trim()) {  // the search help: every prefix with an example
      setItems(PREFIXES.map(p => ({ label: `${shownWord(p)}:`, hint: `${t(HINT[p.id])} · ${p.example[getLang() === 'de' ? 'de' : 'en']}`, insert: `${shownWord(p)}:` })))
      return
    }
    if (at && at.id) {
      if (at.id === 'asn') { setItems([]); return }
      const key = at.id
      timer.current = window.setTimeout(() => {
        http.get<{ items: string[] }>('/search/terms', { key, q: at.value, limit: 8 }).then(r => {
          if (n === seq.current) setItems(r.items.map(v => ({ label: v, insert: valueInsert(at, v) })))
        }).catch(() => { if (n === seq.current) setItems([]) })
      }, 120)
      return
    }
    if (at && at.word.length >= 2) {
      setItems(prefixesFor(at.word).map(p => ({ label: `${at.neg}${shownWord(p)}:`, hint: t(HINT[p.id]), insert: `${at.neg}${shownWord(p)}:` })))
      return
    }
    setItems([])
  }

  const take = (it: Item) => {
    const el = input.current
    const caret = el?.selectionStart ?? q.length
    const at = tok ?? tokenAt(q, caret) ?? { start: caret, end: caret, neg: '', word: '', id: null, value: '' }
    const next = q.trim() ? replaceToken(q, at, it.insert) : { text: it.insert, caret: it.insert.length }
    // at once, not in the next frame: whoever typed on at once found the caret moved back into what they wrote
    flushSync(() => setQ(next.text))
    el?.focus(); el?.setSelectionRange(next.caret, next.caret)
    refresh(next.text, next.caret)
  }

  const shown = open && items.length > 0
  const onKey = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (!shown) return
    if (e.key === 'ArrowDown') { e.preventDefault(); setActive(i => (i + 1) % items.length) }
    else if (e.key === 'ArrowUp') { e.preventDefault(); setActive(i => (i <= 0 ? items.length - 1 : i - 1)) }
    else if ((e.key === 'Enter' || e.key === 'Tab') && active >= 0) { e.preventDefault(); take(items[active]) }
    else if (e.key === 'Escape') { e.preventDefault(); setOpen(false) }
  }
  return (
    <form className={`search${ai ? ' with-ai' : ''}`} role="search" onSubmit={e => { e.preventDefault(); setOpen(false); nav(`/documents?q=${encodeURIComponent(q)}${app ? `&app=${encodeURIComponent(app)}` : ''}`) }}>
      <input ref={input} type="search" value={q} placeholder={t('search')} aria-label={t('search')} role="combobox" aria-autocomplete="list"
        aria-expanded={shown} aria-controls={list} aria-activedescendant={shown && active >= 0 ? `${list}-${active}` : undefined}
        onChange={e => { setQ(e.target.value); setOpen(true); refresh(e.target.value, e.target.selectionStart ?? e.target.value.length) }}
        onFocus={e => { setOpen(true); refresh(e.target.value, e.target.selectionStart ?? e.target.value.length) }}
        onBlur={() => window.setTimeout(() => setOpen(false), 150)} onKeyDown={onKey} />
      {shown && (
        <ul className="search-suggest" id={list} role="listbox" aria-label={t('spTitle')}>
          {!q.trim() && <li className="search-suggest-head small muted" role="presentation">{t('spTitle')} · <Link to="/help/documents" onMouseDown={e => e.preventDefault()}>{t('help')}</Link></li>}
          {items.map((it, i) => (
            <li key={`${it.insert}-${i}`} id={`${list}-${i}`} role="option" aria-selected={i === active} className={i === active ? 'on' : ''}
              onMouseDown={e => { e.preventDefault(); take(it) }}>
              <code>{it.label}</code>{it.hint && <span className="small muted"> {it.hint}</span>}
            </li>
          ))}
        </ul>
      )}
      {ai && <>
        <button type="button" className="search-ai" aria-label={t('aiSearchLabel')} aria-describedby="search-ai-tip" onClick={ask}>
          <span aria-hidden="true">✦</span>{t('aiSearchBadge')}
        </button>
        <span className="search-ai-tip" id="search-ai-tip" role="tooltip">{t('aiSearchHint')}</span>
      </>}
    </form>
  )
}
