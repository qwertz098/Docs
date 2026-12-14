// Settings › OpenTodo: the person's own connection (backend todos.py). The address and their API token, checked
// before they are stored; the token is never shown again (empty keeps it). The address is fixed when the installation
// runs its own OpenTodo (DOCS_OPENTODO_URL). Default project, "done → tag done", the webhook back to Docs (made in
// OpenTodo when it can be, else its address to enter there and the secret to paste).
import { useEffect, useState } from 'react'
import { confirmDialog } from '../components/Dialog'
import { Load } from '../components/Load'
import { useBusy, useLoad } from '../lib/hooks'
import { reloadTodoConnection, todoApi, type TodoCheck, type TodoConnection } from '../lib/opentodo'
import { toast } from '../lib/toast'
import { fmtDate, t, tMaybe } from '../i18n'

export function OpenTodoPage() {
  const state = useLoad(() => todoApi.connection(), [])
  return <Load state={state}>{c => <ConnectionForm key={`${c.base_url ?? ''}${c.hook}`} c={c} onSaved={x => { state.setData(x); void reloadTodoConnection() }} />}</Load>
}

function ConnectionForm({ c, onSaved }: { c: TodoConnection; onSaved: (c: TodoConnection) => void }) {
  const [form, setForm] = useState({ base_url: c.base_url ?? '', token: '', project: c.default_project_id ?? '', docs_url: c.docs_url_fixed ? '' : (c.docs_url ?? location.origin),
    done_tag: !!c.done_tag, hook_secret: '' })
  const [check, setCheck] = useState<TodoCheck | null>(null)
  const [busy, run] = useBusy()
  // the projects to choose from (and the account as it is now), quietly when the page opens
  useEffect(() => { if (c.connected) todoApi.check().then(setCheck).catch(() => undefined) }, [c.connected])
  const projectName = (id: string) => check?.projects.find(p => p.id === id)?.name ?? (id === c.default_project_id ? c.default_project_name : null) ?? null
  const save = () => run(async () => {
    const out = await todoApi.connect({ base_url: c.base_url_fixed ? '' : form.base_url.trim(), token: form.token.trim() || undefined, default_project_id: form.project || null,
      default_project_name: form.project ? projectName(form.project) : null, docs_url: c.docs_url_fixed ? undefined : form.docs_url.trim() || null,
      done_tag: form.done_tag, hook_secret: form.hook_secret.trim() || undefined })
    onSaved(out)
  }, t('saved'))
  const test = () => run(async () => setCheck(await todoApi.check()))
  const disconnect = async () => {
    if (!await confirmDialog(t('otDisconnectAsk'), { text: t('otDisconnectHint'), ok: t('otDisconnect'), danger: true })) return
    await run(async () => { await todoApi.disconnect(); onSaved({ connected: false, hook: 'off' }) }, t('otDisconnected'))
  }
  const copy = (text: string) => { navigator.clipboard?.writeText(text).then(() => toast(t('copied'))).catch(() => undefined) }
  const projects = check?.projects ?? (c.default_project_id ? [{ id: c.default_project_id, name: c.default_project_name }] : [])
  return (
    <section className="col" style={{ gap: 14, maxWidth: 820 }}>
      <p className="small muted" style={{ margin: 0 }}>{t('otIntro')}</p>
      <form className="card col" style={{ gap: 10 }} onSubmit={e => { e.preventDefault(); void save() }}>
        <label className="f">{t('otAddress')}
          {c.base_url_fixed ? <input className="field" value={c.base_url ?? ''} readOnly aria-describedby="ot-address-fixed" />
            : <input className="field" type="url" required placeholder="https://todo.example.com" value={form.base_url}
              onChange={e => setForm({ ...form, base_url: e.target.value })} autoComplete="off" />}
        </label>
        {c.base_url_fixed && <div id="ot-address-fixed" className="small muted">{t('otAddressFixed')}</div>}
        <label className="f">{t('otToken')}<input className="field mono" type="password" autoComplete="new-password" value={form.token} required={!c.connected}
          placeholder={c.connected ? t('otTokenKeep') : 'ot_…'} onChange={e => setForm({ ...form, token: e.target.value })} /></label>
        <div className="small muted">{t('otTokenHint')}</div>
        {c.connected && <>
          <label className="f">{t('otDefaultProject')}
            <select className="field" value={form.project} onChange={e => setForm({ ...form, project: e.target.value })}>
              <option value="">{t('otInbox')}</option>
              {projects.map(p => <option key={p.id} value={p.id}>{p.name ?? `${t('otEncryptedTitle')} ${p.id.slice(0, 8)}`}</option>)}
            </select>
          </label>
          <label className="row small"><input type="checkbox" checked={form.done_tag} onChange={e => setForm({ ...form, done_tag: e.target.checked })} />{t('otDoneTag')}</label>
        </>}
        <label className="f">{t('otDocsUrl')}
          {c.docs_url_fixed ? <input className="field" value={c.docs_url ?? ''} readOnly aria-describedby="ot-docs-fixed" />
            : <input className="field" type="url" value={form.docs_url} onChange={e => setForm({ ...form, docs_url: e.target.value })} />}
        </label>
        {c.docs_url_fixed && <div id="ot-docs-fixed" className="small muted">{t('otDocsUrlFixed')}</div>}
        <div className="row">
          <button className="btn primary" disabled={busy}>{c.connected ? t('save') : t('otConnect')}</button>
          {c.connected && <button type="button" className="btn" disabled={busy} onClick={() => void test()}>{t('otCheck')}</button>}
          <div className="grow" />
          {c.connected && <button type="button" className="btn danger" disabled={busy} onClick={() => void disconnect()}>{t('otDisconnect')}</button>}
        </div>
        {c.connected && <div className="small" role="status">
          {t('otCheckOk', (check?.account ?? c.account) || '–', (check?.server_version ?? c.server_version) || '–')}
          {c.checked_at && <span className="muted"> · {fmtDate(c.checked_at)}</span>}
        </div>}
        {(check?.encrypted ?? c.encrypted) && <div className="small warn-text" role="note">{t('otEncrypted')}</div>}
        {c.last_error && <div className="small warn-text" role="alert">{c.last_error}</div>}
      </form>
      {c.connected && (
        <div className="card col" style={{ gap: 8 }}>
          <b>{t('otHook')}</b>
          <div className="small">{t(c.hook === 'auto' ? 'otHookAuto' : c.hook === 'manual' ? 'otHookManual' : 'otHookOff')}
            {c.hook_seen_at && <span className="muted"> · {t('otHookSeen', fmtDate(c.hook_seen_at))}</span>}</div>
          {c.hook_note && <div className="small warn-text" role="note">{tMaybe(`otHookNote_${c.hook_note}`) ?? tMaybe(`errCode_${c.hook_note}`) ?? c.hook_note}</div>}
          {c.hook !== 'auto' && c.hook_url && <>
            <div className="small muted">{t('otHookManualHint')}</div>
            <div className="row"><input className="field mono grow" readOnly value={c.hook_url} aria-label={t('otHookUrl')} onFocus={e => e.target.select()} />
              <button type="button" className="btn sm" onClick={() => copy(c.hook_url!)}>{t('copy')}</button></div>
            <form className="row" onSubmit={e => { e.preventDefault(); void save() }}>
              <input className="field mono grow" type="password" autoComplete="off" placeholder="whsec_…" aria-label={t('otHookSecret')} value={form.hook_secret}
                onChange={e => setForm({ ...form, hook_secret: e.target.value })} />
              <button className="btn sm" disabled={busy || !form.hook_secret.trim()}>{t('save')}</button>
            </form>
          </>}
        </div>
      )}
    </section>
  )
}
