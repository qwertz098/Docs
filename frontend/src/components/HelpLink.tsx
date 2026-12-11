import { Link, useInRouterContext } from 'react-router-dom'
import { t } from '../i18n'

/** A small "?" that leads to the matching help topic. */
export function HelpLink({ topic }: { topic: string }) {
  if (!useInRouterContext()) return null  // the intake app has no help pages
  return <Link to={`/help/${topic}`} className="help-link" title={t('help')} aria-label={t('help')}>?</Link>
}
