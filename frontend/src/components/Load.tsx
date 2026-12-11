// Loading, error and empty states for pages, the error boundary around the routes, and the "not found" page.
import { Component, type ErrorInfo, type ReactNode } from 'react'
import { Link } from 'react-router-dom'
import { ApiError, errorText } from '../lib/http'
import type { Loaded } from '../lib/hooks'
import { usePageTitle } from '../lib/hooks'
import { t } from '../i18n'

/** An error that stays on the page, with the server's explanation and "Try again". */
export function ErrorBox({ error, onRetry }: { error: unknown; onRetry?: () => void }) {
  return (
    <div className="card errorbox" role="alert">
      <b>{error instanceof ApiError && error.status === 404 ? t('notFound') : t('loadFailed')}</b>
      <span className="small">{errorText(error)}</span>
      {onRetry && <button className="btn" onClick={onRetry}>{t('retry')}</button>}
    </div>
  )
}

/** Shows `children(data)` once loaded; before that "Loading…", on failure the error; `empty` when the data is empty. */
export function Load<T>({ state, children, empty, isEmpty }: {
  state: Loaded<T>; children: (data: T) => ReactNode; empty?: ReactNode; isEmpty?: (d: T) => boolean
}) {
  if (state.data === undefined) {
    if (state.error) return <ErrorBox error={state.error} onRetry={state.reload} />
    return <p className="muted loading" role="status">{t('loading')}</p>
  }
  return <>
    {state.error ? <ErrorBox error={state.error} onRetry={state.reload} /> : null}
    {empty && (isEmpty ? isEmpty(state.data) : Array.isArray(state.data) && state.data.length === 0) ? <p className="muted">{empty}</p> : children(state.data)}
  </>
}

export function NotFound() {
  usePageTitle(t('notFound'))
  return (
    <section className="done-state">
      <h1 className="big" tabIndex={-1}>{t('notFound')}</h1>
      <div>{t('notFoundHint')}</div>
      <div className="row"><Link className="btn" to="/">{t('stack')}</Link><Link className="btn" to="/documents">{t('documents')}</Link></div>
    </section>
  )
}

/** A page that breaks shows a message instead of a white screen; the rest of the app keeps working. */
export class ErrorBoundary extends Component<{ children: ReactNode }, { error: Error | null }> {
  state = { error: null as Error | null }
  static getDerivedStateFromError(error: Error) { return { error } }
  componentDidCatch(error: Error, info: ErrorInfo) { console.error(error, info.componentStack) }
  render() {
    if (!this.state.error) return this.props.children
    return (
      <div className="card errorbox" role="alert">
        <b>{t('pageBroke')}</b>
        <span className="small mono">{this.state.error.message}</span>
        <div className="row">
          <button className="btn" onClick={() => this.setState({ error: null })}>{t('retry')}</button>
          <a className="btn ghost" href={location.pathname.startsWith('/') && !location.hash ? '/' : '#/'}>{t('stack')}</a>
        </div>
      </div>
    )
  }
}
