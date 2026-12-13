// The versions of a document's file (document.add_version): newest first with date, size, short checksum and who,
// each to open and download, the current one marked; a person adds a new version to a document they may change (an
// app's document is changed in the app: the server answers 409 app_owned). Older versions stay as they are.
import { useRef } from 'react'
import { api, fileUrl, type DocDetail, type FileInfo } from '../api'
import { fmtBytes, t } from '../i18n'
import { fmtDate } from '../lib/docs'
import { useBusy } from '../lib/hooks'

export function Versions({ doc, readOnly, onDone }: { doc: DocDetail; readOnly: boolean; onDone: (d: DocDetail) => void }) {
  const input = useRef<HTMLInputElement>(null)
  const [busy, run] = useBusy()
  const mains = doc.files.filter(f => f.role === 'main').sort((a, b) => b.version - a.version)
  const current = mains[0]?.version
  const upload = (file: File) => run(async () => { onDone((await api.addVersion(doc.id, file)).document) }, t('verAdded', file.name))
  return (
    <div className="card col" data-testid="versions">
      <div className="row"><span className="small muted grow">{mains.length > 1 ? t('verTitleN', mains.length) : t('verTitle')}</span>
        {!readOnly && !doc.deleted_at && <>
          <button type="button" className="btn ghost sm" disabled={busy} title={t('verNewHint')} onClick={() => input.current?.click()}>＋ {t('verNew')}</button>
          <input ref={input} type="file" hidden onChange={e => { const f = e.target.files?.[0]; e.target.value = ''; if (f) void upload(f) }} />
        </>}
      </div>
      <ul className="versions" style={{ margin: 0, paddingLeft: 0, listStyle: 'none' }}>
        {mains.map(f => <VersionRow key={f.id} f={f} current={f.version === current} />)}
      </ul>
    </div>
  )
}

function VersionRow({ f, current }: { f: FileInfo; current: boolean }) {
  return (
    <li className="col" style={{ gap: 2, padding: '4px 0' }} data-version={f.version}>
      <div className="row" style={{ gap: 6, flexWrap: 'wrap' }}>
        <b className="small">{t('verN', f.version)}</b>
        {current && <span className="chip mini">{t('verCurrent')}</span>}
        <a href={fileUrl(f.id)} target="_blank" rel="noreferrer" className="small" style={{ overflowWrap: 'anywhere' }}>{f.filename}</a>
        <a className="btn ghost sm" href={fileUrl(f.id, true)} title={t('download')} aria-label={`${t('download')} ${f.filename}`}>⤓</a>
      </div>
      <span className="small muted">
        {f.created_at ? fmtDate(f.created_at) : ''} · {fmtBytes(f.size_bytes)} · <span className="mono" title={f.sha256}>{f.sha256.slice(0, 12)}…</span>
        {f.created_by ? ` · ${f.created_by}` : ''}
      </span>
      {/* a file of copied pages (split, merge, separator sheets) names how many documents it came from */}
      {f.derived && f.derived.how !== 'unlocked' && <span className="small muted">{t(f.derived.how === 'merge' ? 'derivedMerge' : f.derived.how === 'separator' ? 'derivedSeparator' : 'derivedSplit', (f.derived.from?.length ?? 0) + (f.derived.hidden ?? 0))}</span>}
    </li>
  )
}
