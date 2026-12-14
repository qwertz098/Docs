// Administration › Apps: service tokens of other apps of the suite (the ERP above all, decision of 2026-12-13). A token
// acts as its app, never as a person, and reaches only that app's documents; who may read them in Docs, the app decides
// (Docs asks it at DOCS_ERP_URL). A token made here is shown once; only its hash is stored (backend apps.py).
import { useState } from 'react'
import { api, type AppToken } from '../api'
import { Dialog, confirmDialog } from '../components/Dialog'
import { Load } from '../components/Load'
import { useBusy, useLoad } from '../lib/hooks'
import { toast } from '../lib/toast'
import { fmtDate, t } from '../i18n'

export function AppsPage() {
  const status = useLoad(() => api.apps(), [])
  const [busy, run] = useBusy()
  const [nu, setNu] = useState({ app: 'erp', name: '' })
  const [made, setMade] = useState<(AppToken & { token: string }) | null>(null)
  const revoke = async (tk: AppToken) => {
    if (!await confirmDialog(t('appsRevokeAsk', tk.name), { text: t('appsRevokeHint'), ok: t('appsRevoke'), danger: true })) return
    await run(async () => { await api.revokeAppToken(tk.id); status.reload() }, t('appsRevoked', tk.name))
  }
  return (
    <section className="col" style={{ gap: 14, maxWidth: 980 }}>
      <h2>{t('appsNav')}</h2>
      <div className="small muted">{t('appsHint')}</div>
      <Load state={status}>{st => <>
        <div className="card col" style={{ gap: 6 }}>
          <b>{t('appsErp')}</b>
          {/* without sign-in Docs never asks the ERP (owner's decision of 2026-12-14): the address only, no "asks" */}
          {st.erp_url ? <div className="small">{t(st.no_sign_in ? 'appsErpAddress' : 'appsErpUrl', st.erp_url)}</div> : <div className="small warn-text" role="status">{t('appsErpNoUrl')}</div>}
          {st.erp_url && !st.erp_token && <div className="small warn-text" role="status">{t('appsErpNoToken')}</div>}
          {st.erp_url && st.no_sign_in && <div className="small warn-text" role="status">{t('appsNoSignIn')}</div>}
          <div className="small muted">{t('appsBind', String(st.bind_hours))}</div>
          {Object.entries(st.documents).map(([app, n]) => <div key={app} className="small">{t('appsDocs', app, String(n), String(st.unbound[app] ?? 0))}</div>)}
          {st.env_apps.length > 0 && <div className="small muted">{t('appsEnv', st.env_apps.join(', '))}</div>}
          {st.env_problems.length > 0 && <div className="small warn-text">{t('appsEnvBad', st.env_problems.join(', '))}</div>}
        </div>
        <h3>{t('appsTokens')}</h3>
        {st.tokens.length === 0 && <p className="muted small">{t('appsNone')}</p>}
        {st.tokens.map(tk => (
          <div key={tk.id} className="card row">
            <b className="grow">{tk.name}</b>
            <span className="small muted">{[tk.app, t('appsMade', fmtDate(tk.created_at)), tk.last_used_at ? t('appsUsed', fmtDate(tk.last_used_at, true)) : t('appsNever')].join(' · ')}</span>
            <button className="btn sm ghost danger" disabled={busy} onClick={() => { revoke(tk).catch(() => undefined) }}>{t('appsRevoke')}</button>
          </div>
        ))}
      </>}</Load>
      <form className="row" onSubmit={e => { e.preventDefault(); run(async () => { setMade(await api.createAppToken(nu.app.trim(), nu.name.trim())); setNu({ app: 'erp', name: '' }); status.reload() }) }}>
        <input className="field" style={{ width: 120 }} autoComplete="off" autoCapitalize="none" spellCheck={false} placeholder={t('appsApp')} aria-label={t('appsApp')} value={nu.app} onChange={e => setNu({ ...nu, app: e.target.value })} />
        <input className="field" style={{ width: 240 }} autoComplete="off" placeholder={t('appsLabel')} aria-label={t('appsLabel')} value={nu.name} onChange={e => setNu({ ...nu, name: e.target.value })} />
        <button className="btn" disabled={busy || !nu.app.trim() || !nu.name.trim()}>{t('appsCreate')}</button>
      </form>
      {made && (
        <Dialog labelledBy="apps-made" onClose={() => setMade(null)} className="ask">
          <div className="col">
            <h2 id="apps-made">{t('appsCreated', made.app)}</h2>
            <code className="mono" style={{ wordBreak: 'break-all' }}>{made.token}</code>
            <p className="small warn-text" style={{ margin: 0 }}>{t('appsCreatedHint')}</p>
            <div className="row dlg-actions">
              <button className="btn ghost" onClick={() => { navigator.clipboard?.writeText(made.token).then(() => toast(t('copied'))).catch(() => undefined) }}>{t('copy')}</button>
              <button className="btn primary" autoFocus onClick={() => setMade(null)}>{t('done')}</button>
            </div>
          </div>
        </Dialog>
      )}
    </section>
  )
}
