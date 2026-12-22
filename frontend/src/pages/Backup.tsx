// Administration › Backup: back up now, the plan (rhythm, full or differential, retention, target), integrity runs, the
// sets with check and restore. Restoring brings back what is missing (same ids); nothing is overwritten or removed.
import { useEffect, useState } from 'react'
import { HelpLink } from '../components/HelpLink'
import { ErrorBox } from '../components/Load'
import { api, type Info } from '../api'
import { http } from '../lib/http'
import { usePoll } from '../lib/hooks'
import { useUnsaved } from '../lib/unsaved'
import { toast, toastError } from '../lib/toast'
import { fmtBytes, fmtDate, jobText, t, type Key } from '../i18n'

type Plan = {
  enabled: boolean; rhythm: string; weekday: number; day: number; time: string; mode: string; full_every: string; keep_full: number
  target: string; webdav_url: string; webdav_user: string; has_webdav_password: boolean; rclone_remote: string; keep_local: boolean
  rclone_available: boolean; local_dir: string; last_run?: string | null; last_ok?: string | null; last_error?: string | null
  last_set?: string | null; next_run?: string | null; retention_paused?: boolean
}
type Integrity = {
  before_backup: boolean; own_rhythm: boolean; rhythm: string; weekday: number; day: number; time: string; check_backups: boolean
  last_run?: string | null; last_ok?: string | null; next_run?: string | null; files: number; bytes: number; seconds: number; problems: string[]
}
type BackupSet = { name: string; documents: number; size_bytes: number; kind: string; base?: string | null; scheduled: boolean; problems: string[] }
type JobText = { code?: string | null; args?: string[]; text: string }
type Job = { state: string; label: string; total: number; new: number; skipped: number; errors: string[]; message: string; notes?: JobText[]; problems?: JobText[] }

const call = <T,>(method: string, path: string, body?: unknown): Promise<T> => (method === 'GET' ? http.get<T>(path) : method === 'PUT' ? http.put<T>(path, body) : http.post<T>(path, body))
const fail = toastError
const weekday = (n: number) => new Date(2026, 0, 5 + n).toLocaleDateString(document.documentElement.lang || undefined, { weekday: 'long' })

/** Rhythm fields shared by the plan and the integrity runs. */
function Rhythm({ v, set }: { v: { rhythm: string; weekday: number; day: number; time: string }; set: (p: Partial<typeof v>) => void }) {
  return (
    <div className="row wrap">
      <select className="field" style={{ width: 150 }} value={v.rhythm} onChange={e => set({ rhythm: e.target.value })} aria-label={t('rhythm' as Key)}>
        {['daily', 'weekly', 'monthly'].map(r => <option key={r} value={r}>{t(`every_${r}` as Key)}</option>)}
      </select>
      {v.rhythm === 'weekly' && <select className="field" style={{ width: 150 }} value={v.weekday} onChange={e => set({ weekday: Number(e.target.value) })} aria-label={t('weekdayLabel')}>
        {[0, 1, 2, 3, 4, 5, 6].map(n => <option key={n} value={n}>{weekday(n)}</option>)}
      </select>}
      {v.rhythm === 'monthly' && <label className="row small">{t('onDay')}<input className="field" type="number" min={1} max={28} style={{ width: 70 }} value={v.day} onChange={e => set({ day: Number(e.target.value) })} /></label>}
      <label className="row small">{t('atTime')}<input className="field" type="time" style={{ width: 110 }} value={v.time} onChange={e => set({ time: e.target.value })} /></label>
    </div>
  )
}

function Status({ ok, error, last, next }: { ok?: string | null; error?: string | null; last?: string | null; next?: string | null }) {
  return (
    <div className="small col" style={{ gap: 2 }}>
      {last && <span className={error ? 'warn' : 'ok-text'}>{error ? `✗ ${fmtDate(last, true)}: ${error}` : `✓ ${t('lastOk')}: ${fmtDate(ok ?? last, true)}`}</span>}
      {error && ok && <span className="muted">{t('lastOk')}: {fmtDate(ok, true)}</span>}
      {next && <span className="muted">{t('nextRun')}: {fmtDate(next, true)}</span>}
    </div>
  )
}

type ExportFolder = { enabled: boolean; pattern: string; copies: string; folder: string; places: string[]; example: string
  last_run?: string | null; last_ok?: string | null; last_error?: string | null; counts?: Record<string, number> | null; pending: number
  /** Tesseract is installed: searchable copies can be made */
  text_layer?: boolean }

/** The live export folder: originals by a file name pattern, copies as shown or searchable, index.html to search offline. */
function ExportFolderCard() {
  const [x, setX] = useState<ExportFolder | null>(null)
  const [saved, setSaved] = useState<ExportFolder | null>(null)
  const [busy, setBusy] = useState('')
  const load = (v: ExportFolder) => { setX(v); setSaved(v) }
  useEffect(() => { call<ExportFolder>('GET', '/export-folder').then(load).catch(fail) }, [])
  const unsaved = !!x && !!saved && (x.enabled !== saved.enabled || x.pattern !== saved.pattern || x.copies !== saved.copies)
  useUnsaved(unsaved)
  if (!x) return null
  const go = async (name: string, fn: () => Promise<ExportFolder>, done: string) => {
    setBusy(name)
    try { load(await fn()); toast(done) } catch (e) { fail(e) } finally { setBusy('') }
  }
  const save = () => go('save', () => call<ExportFolder>('PUT', '/export-folder', { enabled: x.enabled, pattern: x.pattern, copies: x.copies }), t('saved'))
  const c = x.counts
  return (
    <div className="card col" style={{ gap: 12 }} data-testid="export-folder">
      <div className="row"><b className="grow">{t('exfTitle')}</b>
        <label className="check"><input type="checkbox" checked={x.enabled} onChange={e => setX({ ...x, enabled: e.target.checked })} />{t('on')}</label></div>
      <div className="small muted">{t('exfHint')}</div>
      <div className="small">{t('exfFolder')}: <span className="mono">{x.folder}</span></div>
      <label className="f">{t('exfPattern')}
        <input className="field mono" value={x.pattern} onChange={e => setX({ ...x, pattern: e.target.value })} spellCheck={false} />
        <span className="small muted">{t('exfPlaces', x.places.map(p => `{${p}}`).join(' '))}</span>
        {x.example && <span className="small muted">{t('exfExample')}: <span className="mono">{x.example}</span></span>}
      </label>
      <fieldset className="col" style={{ gap: 4 }}>
        <legend className="small">{t('exfCopies')}</legend>
        {(['none', 'turned', 'all'] as const).map(k => (
          <label key={k} className="row small radio-row"><input type="radio" name="exf-copies" checked={x.copies === k} disabled={k === 'all' && x.text_layer === false && x.copies !== 'all'} onChange={() => setX({ ...x, copies: k })} /> {t(k === 'none' ? 'exfCopiesNone' : k === 'turned' ? 'exfCopiesTurned' : 'exfCopiesAll')}{k === 'all' && x.text_layer === false ? ` – ${t('exfNoOcr')}` : ''}</label>
        ))}
      </fieldset>
      <div className="row wrap">
        <button className="btn primary" disabled={!!busy} onClick={save}>{t('save')}</button>
        <button className="btn" disabled={!!busy || unsaved} title={unsaved ? t('exfUnsaved') : undefined} onClick={() => go('run', () => call<ExportFolder>('POST', '/export-folder/run'), t('exfDone'))}>{busy === 'run' ? '…' : t('exfRun')}</button>
        <div className="grow" />
        <Status ok={x.last_ok} error={x.last_error} last={x.last_run} />
      </div>
      {unsaved && <div className="small warn-text">{t('exfUnsaved')}</div>}
      {c && <div className="small muted">{t('exfCounts', c.written ?? 0, c.removed ?? 0, c.kept ?? 0)}{x.pending > 0 ? ` · ${t('exfPending', x.pending)}` : ''}</div>}
    </div>
  )
}

type FileEncryption = { encrypted: boolean; files: number; waiting: number; failed: number; locked: number; key_in?: string | null; key_file: string }

/** Whether the stored files lie encrypted on the disk; after a change the server turns them over in the background. */
function FileEncryptionCard() {
  const [x, setX] = useState<FileEncryption | null>(null)
  const [on, setOn] = useState(false)
  const [busy, setBusy] = useState(false)
  const load = (v: FileEncryption) => { setX(v); setOn(v.encrypted) }
  useEffect(() => { call<FileEncryption>('GET', '/file-encryption').then(load).catch(fail) }, [])
  const unsaved = !!x && on !== x.encrypted
  useUnsaved(unsaved)
  usePoll(!!x && x.waiting > x.failed, async () => {  // follow the background run; what is ticked here stays
    const v = await call<FileEncryption>('GET', '/file-encryption')
    setX(v)
    if (v.waiting <= v.failed) return false
  }, 4000)
  if (!x) return null
  const save = async () => {
    setBusy(true)
    try { load(await call<FileEncryption>('PUT', '/file-encryption', { encrypted: on })); toast(t('saved')) } catch (e) { fail(e) } finally { setBusy(false) }
  }
  const running = x.waiting - x.failed
  return (
    <div className="card col" style={{ gap: 12 }} data-testid="file-encryption">
      <b>{t('fenTitle')}</b>
      <div className="small muted">{t('fenHint')}</div>
      <label className="check"><input type="checkbox" checked={on} onChange={e => setOn(e.target.checked)} />{t('fenOn')}</label>
      {!on && x.encrypted && <div className="small warn-text">{t('fenOffWarn')}</div>}
      <div className="small muted">{t('fenNot')}</div>
      {x.key_in && <div className="small">{x.key_in === 'env' ? t('fenKeyEnv') : t('fenKeyFile', x.key_file)}</div>}
      {x.locked > 0 && <div className="small warn-text">{t('fenLocked', x.locked, x.key_file)}</div>}
      {x.failed > 0 && <div className="small warn-text">{t('fenFailed', x.failed)}</div>}
      <div className="row wrap">
        <button className="btn primary" disabled={busy || !unsaved} onClick={save}>{t('save')}</button>
        <div className="grow" />
        {running > 0 ? <span className="small muted" role="status">{t('fenWaiting', running)}</span>
          : x.encrypted && x.files > 0 && !x.waiting && !x.locked && <span className="small ok-text">✓ {t('fenAll', x.files)}</span>}
      </div>
    </div>
  )
}

export function BackupSettings() {
  const [plan, setPlan] = useState<Plan | null>(null)
  const [pw, setPw] = useState('')
  const [integ, setInteg] = useState<Integrity | null>(null)
  const [sets, setSets] = useState<BackupSet[]>([])
  const [busy, setBusy] = useState('')
  const [job, setJob] = useState<Job | null>(null)
  const [lastUpdate, setLastUpdate] = useState<Info['last_update']>(null)
  useEffect(() => { api.info().then(x => setLastUpdate(x.last_update ?? null)).catch(() => undefined) }, [])
  const load = async () => {
    const [p, i, b] = await Promise.all([call<Plan>('GET', '/backups/plan'), call<Integrity>('GET', '/integrity'), call<{ items: BackupSet[] }>('GET', '/backups')])
    setPlan(p); setInteg(i); setSets(b.items)
  }
  const [error, setError] = useState<unknown>(null)
  useEffect(() => { load().catch(setError) }, [])
  usePoll(job?.state === 'running', async () => {  // follow a running restore
    const j = await call<Job>('GET', '/import')
    setJob(j)
    if (j.state !== 'running') { toast(t('restoreDone', j.new, j.skipped)); load().catch(() => undefined); return false }
  })
  const step = async (name: string, fn: () => Promise<unknown>, done?: string) => {
    setBusy(name)
    try { await fn(); if (done) toast(done); await load() } catch (e) { fail(e) } finally { setBusy('') }
  }
  if (error && !plan) return <ErrorBox error={error} onRetry={() => { setError(null); load().catch(setError) }} />
  if (!plan || !integ) return <p className="muted loading" role="status">{t('loading')}</p>
  const up = (p: Partial<Plan>) => setPlan({ ...plan, ...p })
  const savePlan = () => step('plan', () => call('PUT', '/backups/plan', { ...plan, webdav_password: pw || null }).then(() => setPw('')), t('saved'))
  const kindLabel = (b: BackupSet) => b.kind === 'differential' ? t('setDiff') : b.scheduled ? t('setFull') : t('setManual')
  return (
    <section className="col" style={{ gap: 22, maxWidth: 980 }}>
      <div className="row">
        <h2 className="grow">{t('backups')} <HelpLink topic="backup" /></h2>
        <button className="btn primary" disabled={!!busy} onClick={() => step('now', () => call('POST', '/backups', { label: '' }), t('backupMade'))}>{busy === 'now' ? '…' : t('backupNow')}</button>
      </div>
      <div className="small muted">{t('backupHint')}</div>
      {lastUpdate && <div className="small" data-testid="last-update">{lastUpdate.skipped
        ? t('bkLastUpdateSkipped', lastUpdate.from, lastUpdate.to, fmtDate(lastUpdate.at))
        : t('bkLastUpdate', lastUpdate.from, lastUpdate.to, fmtDate(lastUpdate.at), lastUpdate.backup ?? '–')}</div>}

      <div className="card col" style={{ gap: 12 }}>
        <div className="row"><b className="grow">{t('backupPlan')}</b>
          <label className="check"><input type="checkbox" checked={plan.enabled} onChange={e => up({ enabled: e.target.checked })} />{t('on')}</label></div>
        <Rhythm v={plan} set={up} />
        <div className="row wrap">
          <select className="field" style={{ width: 260 }} value={plan.mode} onChange={e => up({ mode: e.target.value })} aria-label={t('backupMode')}>
            <option value="differential">{t('modeDiff')}</option>
            <option value="full">{t('modeFull')}</option>
          </select>
          {plan.mode === 'differential' && <select className="field" style={{ width: 230 }} value={plan.full_every} onChange={e => up({ full_every: e.target.value })} aria-label={t('fullEvery')}>
            <option value="weekly">{t('fullWeekly')}</option><option value="monthly">{t('fullMonthly')}</option>
          </select>}
          <label className="row small">{t('keepFull')}<input className="field" type="number" min={1} max={100} style={{ width: 70 }} value={plan.keep_full} onChange={e => up({ keep_full: Number(e.target.value) })} /></label>
        </div>
        <div className="small muted">{plan.mode === 'differential' ? t('modeDiffHint') : t('modeFullHint')}</div>
        <div className="row wrap">
          <select className="field" style={{ width: 260 }} value={plan.target} onChange={e => up({ target: e.target.value })} aria-label={t('backupTarget')}>
            <option value="local">{t('targetLocal')}</option>
            <option value="webdav">{t('targetWebdav')}</option>
            <option value="rclone" disabled={!plan.rclone_available}>{t('targetRclone')}{plan.rclone_available ? '' : ` (${t('aiNotInstalled')})`}</option>
          </select>
          {plan.target !== 'local' && <label className="check"><input type="checkbox" checked={plan.keep_local} onChange={e => up({ keep_local: e.target.checked })} />{t('keepLocal')}</label>}
        </div>
        {plan.target === 'local' && <div className="small muted">{t('targetLocalHint', plan.local_dir)}</div>}
        {plan.target === 'webdav' && <div className="row wrap">
          <input className="field grow" style={{ minWidth: 260 }} placeholder="https://cloud.example.org/remote.php/dav/files/me/Docs-Backup/" value={plan.webdav_url} onChange={e => up({ webdav_url: e.target.value })} aria-label={t('webdavUrl')} />
          <input className="field" style={{ width: 160 }} placeholder={t('user')} value={plan.webdav_user} onChange={e => up({ webdav_user: e.target.value })} aria-label={t('user')} />
          <input className="field" style={{ width: 160 }} type="password" placeholder={plan.has_webdav_password ? '••••••' : t('password')} value={pw} onChange={e => setPw(e.target.value)} aria-label={t('password')} />
        </div>}
        {plan.target === 'rclone' && <>
          <input className="field" placeholder="onedrive-crypt:Docs-Backup" value={plan.rclone_remote} onChange={e => up({ rclone_remote: e.target.value })} aria-label={t('targetRclone')} />
          <div className="small muted">{t('targetRcloneHint')}</div>
        </>}
        {plan.target !== 'local' && <div className="small warn-text">{t('targetOutsideHint')}</div>}
        <div className="row wrap">
          <button className="btn primary" disabled={!!busy} onClick={savePlan}>{t('save')}</button>
          <button className="btn" disabled={!!busy} onClick={() => step('test', async () => { const r = await call<{ ok: boolean; message: string }>('POST', '/backups/plan/test'); toast(`${r.ok ? '✓' : '✗'} ${r.message}`) })}>{busy === 'test' ? '…' : t('testTarget')}</button>
          <button className="btn" disabled={!!busy} onClick={() => step('run', () => call('POST', '/backups/plan/run'), t('backupMade'))}>{busy === 'run' ? '…' : t('runPlanNow')}</button>
          <div className="grow" />
          <Status ok={plan.last_ok} error={plan.last_error} last={plan.last_run} next={plan.next_run} />
        </div>
      </div>

      <div className="card col" style={{ gap: 12 }}>
        <b>{t('integrity')}</b>
        <div className="small muted">{t('integrityHint')}</div>
        <label className="check"><input type="checkbox" checked={integ.before_backup} onChange={e => setInteg({ ...integ, before_backup: e.target.checked })} />{t('integrityBefore')}</label>
        <label className="check"><input type="checkbox" checked={integ.check_backups} onChange={e => setInteg({ ...integ, check_backups: e.target.checked })} />{t('integrityBackups')}</label>
        <label className="check"><input type="checkbox" checked={integ.own_rhythm} onChange={e => setInteg({ ...integ, own_rhythm: e.target.checked })} />{t('integrityOwn')}</label>
        {integ.own_rhythm && <Rhythm v={integ} set={p => setInteg({ ...integ, ...p })} />}
        <div className="row wrap">
          <button className="btn primary" disabled={!!busy} onClick={() => step('integ', () => call('PUT', '/integrity', integ), t('saved'))}>{t('save')}</button>
          <button className="btn" disabled={!!busy} onClick={() => step('check', () => call('POST', '/integrity/run'))}>{busy === 'check' ? '…' : t('integrityNow')}</button>
          <div className="grow" />
          <Status ok={integ.last_ok} error={integ.problems.length ? t('integrityFound', integ.problems.length) : null} last={integ.last_run} next={integ.next_run} />
        </div>
        {integ.last_run && <div className="small muted">{t('integrityResult', integ.files, fmtBytes(integ.bytes), integ.seconds)}</div>}
        {integ.problems.length > 0 && <ul className="small warn-text problems">{integ.problems.slice(0, 20).map(p => <li key={p}>{p}</li>)}</ul>}
      </div>

      <FileEncryptionCard />

      <ExportFolderCard />

      {job && job.state === 'running' && <div className="card small">{t('restoring', job.total, job.new, job.skipped)}</div>}
      {job && job.state !== 'running' && (job.message || job.errors.length > 0) && (
        <div className="card small col" style={{ gap: 4 }}>
          {job.notes?.length ? job.notes.map((n, i) => <div key={i} className="warn-text">{jobText(n)}</div>) : job.message && <div className="warn-text">{job.message}</div>}
          {job.errors.length > 0 && <details><summary>{t('impErrors')}</summary><ul className="problems">{(job.problems?.length ? job.problems.map(jobText) : job.errors).map((e, i) => <li key={i}>{e}</li>)}</ul></details>}
        </div>
      )}
      <div className="col" style={{ gap: 8 }}>
        <b>{t('backupSets')}</b>
        {sets.length === 0 && <div className="small muted">{t('empty')}</div>}
        {sets.map(b => (
          <div key={b.name} className="card row wrap">
            <span className="mono grow">{b.name}</span>
            <span className={`badge-soft ${b.kind}`}>{kindLabel(b)}</span>
            <span className="muted small">{t('count', b.documents)} · {fmtBytes(b.size_bytes)}</span>
            {b.problems.length > 0 && <span className="warn small" title={b.problems.join('\n')} aria-label={t('integrityFound', b.problems.length)}>⚠ {b.problems.length}</span>}
            <button className="btn" disabled={!!busy} onClick={() => step(`verify-${b.name}`, async () => { const r = await call<{ ok: boolean; problems: string[] }>('POST', `/backups/${encodeURIComponent(b.name)}/verify`); if (r.ok) toast(t('backupOk')); else toastError(r.problems.slice(0, 3).join('; ')) })}>{busy === `verify-${b.name}` ? '…' : t('verify')}</button>
            <button className="btn" disabled={!!busy || job?.state === 'running'} title={t('restoreHint')} onClick={() => step('restore', async () => setJob(await call<Job>('POST', `/backups/${encodeURIComponent(b.name)}/restore`)))}>{t('restore')}</button>
          </div>
        ))}
        <div className="small muted">{t('restoreHint')}</div>
      </div>
    </section>
  )
}
