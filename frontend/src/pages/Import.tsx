// Settings › Sources › Import: from Paperless-ngx (export folder or API), Papra (data folder or API) or a Docs backup
// set. First "Check" counts what is there, then the import runs in the background; a second run only adds what is new.
import { useEffect, useState } from 'react'
import { HelpLink } from '../components/HelpLink'
import { http } from '../lib/http'
import { useBusy, usePoll } from '../lib/hooks'
import { jobText, t, type Key } from '../i18n'

const call = <T,>(method: string, path: string, body?: unknown): Promise<T> => (method === 'GET' ? http.get<T>(path) : http.post<T>(path, body))

type Found = { path: string; kind: string; label: string }
type JobText = { code?: string | null; args?: string[]; text: string }
type Job = { state: string; label: string; total: number; new: number; skipped: number; errors: string[]; message: string; notes?: JobText[]; problems?: JobText[] }
const KINDS: [string, Key, boolean][] = [
  ['paperless_export', 'impPaperlessExport', true], ['paperless_api', 'impPaperlessApi', false],
  ['papra_data', 'impPapraData', true], ['papra_api', 'impPapraApi', false], ['docs_backup', 'impDocsBackup', true],
]

export function ImportSection() {
  const [kind, setKind] = useState('paperless_export')
  const [found, setFound] = useState<{ import_dir: string; items: Found[] } | null>(null)
  const [path, setPath] = useState('')
  const [url, setUrl] = useState('')
  const [token, setToken] = useState('')
  const [trash, setTrash] = useState(false)
  const [check, setCheck] = useState<{ ok: boolean; label: string; summary: Record<string, unknown>; message: string } | null>(null)
  const [job, setJob] = useState<Job | null>(null)
  const folder = KINDS.find(k => k[0] === kind)![2]
  useEffect(() => { call<typeof found>('GET', '/import/found').then(setFound).catch(() => {}); call<Job>('GET', '/import').then(j => setJob(j.state === 'idle' ? null : j)).catch(() => {}) }, [])
  useEffect(() => { setCheck(null); const f = found?.items.find(x => x.kind === kind); setPath(f?.path ?? '') }, [kind, found])
  usePoll(job?.state === 'running', async () => { const j = await call<Job>('GET', '/import'); setJob(j); if (j.state !== 'running') return false })
  const [busy, run] = useBusy()
  const body = { kind, path, url, token, include_trash: trash }
  const summary = check?.summary ?? {}
  return (
    <div className="card col" style={{ gap: 12 }}>
      <div className="row"><b className="grow">{t('impTitle')}</b><HelpLink topic="import" /></div>
      <div className="small muted">{t('impHint')}</div>
      <div className="row">
        {KINDS.map(([k, label]) => <button key={k} aria-pressed={kind === k} className={`btn sm ${kind === k ? 'primary' : ''}`} onClick={() => setKind(k)}>{t(label)}</button>)}
      </div>
      <div className="small muted">{t(`${kind}Hint` as Key, found?.import_dir ?? '/import')}</div>
      {folder ? (
        <div className="row wrap">
          {found && found.items.filter(x => x.kind === kind).length > 0 && (
            <select className="field" style={{ width: 320 }} value={path} onChange={e => setPath(e.target.value)} aria-label={t('impFound')}>
              {found.items.filter(x => x.kind === kind).map(x => <option key={x.path} value={x.path}>{x.label}</option>)}
            </select>
          )}
          <input className="field grow mono" style={{ minWidth: 240 }} value={path} onChange={e => setPath(e.target.value)} placeholder={`${found?.import_dir ?? '/import'}/…`} aria-label={t('path')} />
        </div>
      ) : (
        <div className="row wrap">
          <input className="field grow" style={{ minWidth: 260 }} value={url} onChange={e => setUrl(e.target.value)} placeholder={kind === 'papra_api' ? 'https://papra.example.org' : 'https://paperless.example.org'} aria-label={t('url')} />
          <input className="field" style={{ width: 260 }} type="password" value={token} onChange={e => setToken(e.target.value)} placeholder={kind === 'papra_api' ? t('impKey') : t('impToken')} aria-label={t('impToken')} />
        </div>
      )}
      {kind !== 'docs_backup' && <label className="check"><input type="checkbox" checked={trash} onChange={e => setTrash(e.target.checked)} />{t('impTrash')}</label>}
      <div className="row wrap">
        <button className="btn" disabled={busy} onClick={() => run(async () => setCheck(await call('POST', '/import/check', body)))}>{t('impCheck')}</button>
        <button className="btn primary" disabled={busy || !check?.ok || job?.state === 'running'} onClick={() => run(async () => setJob(await call<Job>('POST', '/import', body)))}>{t('impStart')}</button>
        {check && (check.ok
          ? <span className="small ok-text">✓ {check.label}: {t('count', Number(summary.documents ?? 0))}{summary.tags != null ? ` · ${t('impTags', Number(summary.tags))}` : ''}{Array.isArray(summary.organizations) && summary.organizations.length ? ` · ${(summary.organizations as string[]).join(', ')}` : ''}</span>
          : <span className="small warn-text">✗ {check.message}</span>)}
      </div>
      {job && (
        <div className="col small" style={{ gap: 4 }}>
          <div className="row">
            <span className={job.state === 'failed' ? 'warn-text' : job.state === 'running' ? '' : 'ok-text'}>
              {t(`imp_${job.state}` as Key)} · {job.label}: {t('impProgress', job.total, job.new, job.skipped, job.errors.length)}
            </span>
            {job.state === 'running' && <button className="btn sm" disabled={busy} onClick={() => run(async () => setJob(await call<Job>('POST', '/import/stop')))}>{t('aiStop')}</button>}
          </div>
          {job.notes?.length ? job.notes.map((n, i) => <div key={i} className="warn-text">{jobText(n)}</div>) : job.message && <div className="warn-text">{job.message}</div>}
          {job.errors.length > 0 && <details><summary>{t('impErrors')}</summary><ul className="problems">{(job.problems?.length ? job.problems.map(jobText) : job.errors).map((e, i) => <li key={i}>{e}</li>)}</ul></details>}
        </div>
      )}
    </div>
  )
}
