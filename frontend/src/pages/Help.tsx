// Help: topics on the left (phone: list on top), text on the right; every topic has its own address (/help/<id>) so
// pages can link to the right place.
import { Fragment, type ReactNode } from 'react'
import { Link, NavLink, useInRouterContext, useParams } from 'react-router-dom'
import { de, en, type Topic } from '../help'
import { getLang, t } from '../i18n'

function inline(text: string): ReactNode[] {
  const out: ReactNode[] = []
  const re = /\*\*([^*]+)\*\*|\[([^\]]+)\]\((\/[^)]*)\)|`([^`]+)`|\*([^*]+)\*/g
  let last = 0, m: RegExpExecArray | null, i = 0
  while ((m = re.exec(text))) {
    if (m.index > last) out.push(text.slice(last, m.index))
    if (m[1]) out.push(<b key={i++}>{m[1]}</b>)
    else if (m[2]) out.push(<Link key={i++} to={m[3]}>{m[2]}</Link>)
    else if (m[4]) out.push(<code key={i++}>{m[4]}</code>)
    else if (m[5]) out.push(<i key={i++}>{m[5]}</i>)
    last = re.lastIndex
  }
  if (last < text.length) out.push(text.slice(last))
  return out
}

function Body({ text }: { text: string }) {
  return <>{text.split(/\n\s*\n/).map((block, i) => {
    const lines = block.split('\n')
    if (lines.every(l => l.trim().startsWith('- '))) return <ul key={i}>{lines.map((l, j) => <li key={j}>{inline(l.trim().slice(2))}</li>)}</ul>
    if (block.startsWith('## ')) return <h3 key={i}>{inline(block.slice(3))}</h3>
    return <p key={i}>{lines.map((l, j) => <Fragment key={j}>{j > 0 && <br />}{inline(l)}</Fragment>)}</p>
  })}</>
}

export function HelpPage() {
  const { topic = 'start' } = useParams()
  const topics: Topic[] = getLang() === 'de' ? de : en
  const cur = topics.find(x => x.id === topic) ?? topics[0]
  return (
    <section className="help">
      <nav className="help-toc" aria-label={t('help')}>
        <h1>{t('help')}</h1>
        {topics.map(x => <NavLink key={x.id} to={`/help/${x.id}`} className={() => (x.id === cur.id ? 'active' : '')}>{x.title}</NavLink>)}
      </nav>
      <article className="help-body card">
        <h2>{cur.title}</h2>
        <Body text={cur.body} />
      </article>
    </section>
  )
}

/** A small "?" that leads to the matching help topic. */
export function HelpLink({ topic }: { topic: string }) {
  if (!useInRouterContext()) return null  // the intake app has no help pages
  return <Link to={`/help/${topic}`} className="help-link" title={t('help')} aria-label={t('help')}>?</Link>
}
