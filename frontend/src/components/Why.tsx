// "Why this suggestion?": which rule, name or learned entry produced each suggestion of a document, with a link to the
// entry on Settings › Learned (where it can be deleted).
import { Link } from 'react-router-dom'
import type { Suggestion, TagSug, Why } from '../api'
import { t } from '../i18n'

function whyOf(sug: Record<string, unknown>): Why[] {
  const out: Why[] = []
  for (const k of ['correspondent', 'doc_type']) {
    const w = (sug[k] as Suggestion | undefined)?.why
    if (w) out.push(w)
  }
  for (const s of (Array.isArray(sug.tags) ? sug.tags as TagSug[] : [])) if (s && typeof s === 'object' && s.why) out.push(s.why)
  return out
}

export function WhyList({ sug }: { sug: Record<string, unknown> }) {
  const list = whyOf(sug)
  if (!list.length) return null
  return (
    <details className="small why">
      <summary>{t('rv3WhyTitle')}</summary>
      <ul>
        {list.map(w => (
          <li key={`${w.kind}:${w.id}`}>
            <b>{w.name}</b>: {w.by === 'learned'
              ? <>{t('rv3WhyLearned', (w.words ?? []).slice(0, 6).join(', '))} <Link to={`/settings/learned#${w.kind}:${w.id}`}>{t('rv3WhyShow')}</Link></>
              : w.by === 'name' ? t('rv3WhyName') : <>{t('rv3WhyRule')} <Link to="/settings/filing">{t('rv3WhyShow')}</Link></>}
          </li>
        ))}
      </ul>
    </details>
  )
}
