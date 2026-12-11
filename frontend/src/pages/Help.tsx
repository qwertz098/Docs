// Help: table of contents on the left (phone: on top), the topic on the right. /help is the full table of contents
// with every sub-section; every topic has its own address (/help/<id>, sections /help/<id>#<section>), so pages can
// link to the right place with a "?".
import { Fragment, useEffect, useState, type ReactNode } from 'react'
import { Link, NavLink, useInRouterContext, useLocation, useParams } from 'react-router-dom'
import { slug, topics as loadTopics, type Topic } from '../help'
import { t, useLang } from '../i18n'

function inline(text: string): ReactNode[] {
  const out: ReactNode[] = []
  const re = /\*\*([^*]+)\*\*|\[([^\]]+)\]\(([^)\s]+)\)|`([^`]+)`|\*([^*]+)\*/g
  let last = 0, m: RegExpExecArray | null, i = 0
  while ((m = re.exec(text))) {
    if (m.index > last) out.push(text.slice(last, m.index))
    if (m[1]) out.push(<b key={i++}>{m[1]}</b>)
    else if (m[2] && m[3].startsWith('/')) out.push(<Link key={i++} to={m[3]}>{m[2]}</Link>)
    else if (m[2] && m[3].startsWith('https://')) out.push(<a key={i++} href={m[3]} target="_blank" rel="noreferrer">{m[2]}</a>)
    else if (m[2]) out.push(m[2])
    else if (m[4]) out.push(<code key={i++}>{m[4]}</code>)
    else if (m[5]) out.push(<i key={i++}>{m[5]}</i>)
    last = re.lastIndex
  }
  if (last < text.length) out.push(text.slice(last))
  return out
}

/** Markdown subset: headings, paragraphs, lists, code blocks (```), inline marks. */
function Body({ text }: { text: string }) {
  const out: ReactNode[] = []
  let para: string[] = [], list: string[] = [], code: string[] | null = null, table: string[][] = []
  const cells = (l: string) => l.trim().replace(/^\||\|$/g, '').split('|').map(c => c.trim())
  const flush = () => {
    if (table.length) out.push(
      <div key={out.length} className="help-table"><table>
        <thead><tr>{table[0].map((c, j) => <th key={j}>{inline(c)}</th>)}</tr></thead>
        <tbody>{table.slice(1).map((r, i) => <tr key={i}>{r.map((c, j) => <td key={j}>{inline(c)}</td>)}</tr>)}</tbody>
      </table></div>)
    table = []
    if (para.length) out.push(<p key={out.length}>{para.map((l, j) => <Fragment key={j}>{j > 0 && <br />}{inline(l)}</Fragment>)}</p>)
    if (list.length) out.push(<ul key={out.length}>{list.map((l, j) => <li key={j}>{inline(l)}</li>)}</ul>)
    para = []; list = []
  }
  for (const line of text.split('\n')) {
    if (code) {
      if (line.startsWith('```')) { out.push(<pre key={out.length}><code>{code.join('\n')}</code></pre>); code = null } else code.push(line)
      continue
    }
    const l = line.trimEnd()
    if (l.startsWith('```')) { flush(); code = []; continue }
    if (l.trim().startsWith('|')) {
      if (para.length || list.length) flush()
      if (!/^\|?\s*:?-{3,}/.test(l.trim().replace(/^\|/, '').trim()) || !table.length) table.push(cells(l))
      continue
    }
    if (table.length) flush()
    const img = /^!\[([^\]]*)\]\((\/[^)\s]+)\)$/.exec(l.trim())
    if (img) { flush(); const src = import.meta.env.BASE_URL + img[2].slice(1); out.push(<a key={out.length} href={src} target="_blank" rel="noreferrer"><img className="help-img" src={src} alt={img[1]} loading="lazy" /></a>); continue }
    const h = /^(#{2,3}) (.+)$/.exec(l)
    if (h) {
      flush()
      out.push(h[1] === '##' ? <h3 key={out.length} id={slug(h[2])}>{inline(h[2])}</h3> : <h4 key={out.length}>{inline(h[2])}</h4>)
    } else if (!l.trim()) flush()
    else if (/^\s*- /.test(l)) { if (para.length) flush(); list.push(l.trim().slice(2)) }
    else if (list.length && /^\s{2,}\S/.test(l)) list[list.length - 1] += ' ' + l.trim()
    else { if (list.length) flush(); para.push(l) }
  }
  if (code) out.push(<pre key={out.length}><code>{code.join('\n')}</code></pre>)
  flush()
  return <>{out}</>
}

function Contents({ topics }: { topics: Topic[] }) {
  return (
    <article className="help-body card">
      <h2>{t('helpContents')}</h2>
      <ol className="help-contents">
        {topics.map(x => (
          <li key={x.id}>
            <Link to={`/help/${x.id}`}>{x.title}</Link>
            {x.sections.length > 0 && <ul>{x.sections.map(s => <li key={s.id}><Link to={`/help/${x.id}#${s.id}`}>{s.title}</Link></li>)}</ul>}
          </li>
        ))}
      </ol>
    </article>
  )
}

export function HelpPage() {
  const { topic } = useParams()
  const { hash } = useLocation()
  const lang = useLang()
  const [list, setList] = useState<Topic[] | null>(null)
  useEffect(() => { let live = true; loadTopics(lang).then(x => { if (live) setList(x) }); return () => { live = false } }, [lang])
  useEffect(() => {
    if (hash) document.getElementById(decodeURIComponent(hash.slice(1)))?.scrollIntoView({ block: 'start' })
    else window.scrollTo(0, 0)
  }, [hash, topic, list])
  if (!list) return null
  const cur = topic ? list.find(x => x.id === topic) : undefined
  return (
    <section className="help">
      <nav className="help-toc" aria-label={t('help')}>
        <h1>{t('help')}</h1>
        <NavLink to="/help" end className={() => (!cur ? 'active' : '')}>{t('helpContents')}</NavLink>
        {list.map(x => <NavLink key={x.id} to={`/help/${x.id}`} className={() => (x.id === cur?.id ? 'active' : '')}>{x.title}</NavLink>)}
      </nav>
      {cur ? (
        <article className="help-body card">
          <h2>{cur.title}</h2>
          {cur.sections.length > 1 && (
            <nav className="help-sections" aria-label={t('helpContents')}>
              {cur.sections.map(s => <Link key={s.id} to={`#${s.id}`}>{s.title}</Link>)}
            </nav>
          )}
          <Body text={cur.body} />
        </article>
      ) : <Contents topics={list} />}
    </section>
  )
}

/** A small "?" that leads to the matching help topic. */
export function HelpLink({ topic }: { topic: string }) {
  if (!useInRouterContext()) return null  // the intake app has no help pages
  return <Link to={`/help/${topic}`} className="help-link" title={t('help')} aria-label={t('help')}>?</Link>
}
