// Administration › Text recognition languages: Tesseract languages beyond the built-in German and English, loaded
// from the official tessdata_fast 4.1.0 (checksum checked) into DOCS_TESSDATA_DIR as a background download. The
// desktop app's settings use the same commands (ocr.languages, ocr.languages_install, ocr.languages_remove).
import { useEffect } from 'react'
import { api, type OcrLang } from '../api'
import { Load } from '../components/Load'
import { useBusy, useLoad } from '../lib/hooks'
import { afterUndo, useHidden } from '../lib/toast'
import { fmtBytes, t } from '../i18n'

const NAMES: Record<string, string> = { deu: 'de', eng: 'en', fra: 'fr', spa: 'es', ita: 'it', chi_sim: 'zh-Hans', chi_tra: 'zh-Hant', jpn: 'ja', kor: 'ko',
  nld: 'nl', por: 'pt', pol: 'pl', ces: 'cs', dan: 'da', swe: 'sv', fin: 'fi', nor: 'no', rus: 'ru', ukr: 'uk', tur: 'tr', ell: 'el', hun: 'hu',
  ron: 'ro', slk: 'sk', slv: 'sl', hrv: 'hr', cat: 'ca' }

/** The language's name in the reader's language (Intl), with the Tesseract name. */
function label(lang: string): string {
  if (lang === 'osd') return t('ocrLangOsd')
  const base = lang.replace(/_vert$/, '')
  let name = base
  try { name = new Intl.DisplayNames([document.documentElement.lang || 'en'], { type: 'language' }).of(NAMES[base] ?? base) ?? base } catch { /* unknown code */ }
  return `${name}${lang.endsWith('_vert') ? ` (${t('ocrLangVertical')})` : ''}`
}

export function OcrLanguages() {
  const state = useLoad(() => api.ocrLanguages(), [])
  const [busy, run] = useBusy()
  const hidden = useHidden()
  const running = state.data?.job.state === 'running'
  useEffect(() => {
    if (!running) return
    const id = window.setInterval(() => state.reload(), 1500)
    return () => window.clearInterval(id)
  }, [running]) // eslint-disable-line react-hooks/exhaustive-deps
  const row = (x: OcrLang, action: React.ReactNode) => (
    <div key={x.lang} className="row small nowrap" style={{ gap: 8 }}>
      <span className="grow">{label(x.lang)} <code className="muted">{x.lang}</code>{x.builtin && <span className="chip small" style={{ marginLeft: 6 }}>{t('ocrLangBuiltin')}</span>}</span>
      <span className="muted">{fmtBytes(x.size)}</span>
      {action}
    </div>
  )
  return (
    <section className="col" style={{ gap: 14, maxWidth: 820 }}>
      <h2>{t('ocrLangTitle')}</h2>
      <div className="small muted">{t('ocrLangHint')}</div>
      <Load state={state}>{d => {
        const job = d.job
        const missing = d.available.filter(x => !x.installed)
        return <>
          {!d.writable && <div className="small warnbox" role="note">{t('ocrLangReadOnly', d.folder)}</div>}
          {job.state === 'running' && <div className="card col" role="status" style={{ gap: 6 }}>
            <span>{t('ocrLangLoading', job.langs.map(label).join(', '))}</span>
            <progress max={job.total_bytes || 1} value={job.done_bytes} style={{ width: '100%' }} aria-label={t('ocrLangTitle')} />
            <span className="small muted">{fmtBytes(job.done_bytes)} / {fmtBytes(job.total_bytes)}</span>
          </div>}
          {job.state === 'failed' && Object.entries(job.failed).map(([k, v]) => <div key={k} className="small warn-text" role="note">{label(k)}: {v}</div>)}
          <div className="card col" style={{ gap: 6 }}>
            <b>{t('ocrLangInstalled')}</b>
            {d.installed.filter(x => !hidden.has(`ocr-lang-${x.lang}`)).map(x => row(x, x.builtin ? null
              : <button className="btn sm ghost" disabled={busy || running || !d.writable} onClick={() => afterUndo(t('ocrLangRemoved', label(x.lang)), `ocr-lang-${x.lang}`, async () => { await api.ocrRemove([x.lang]); state.reload() })}>{t('ocrLangRemove')}</button>))}
          </div>
          <div className="card col" style={{ gap: 6 }}>
            <b>{t('ocrLangAvailable')}</b>
            {missing.length === 0 && <span className="small muted">{t('ocrLangAll')}</span>}
            {missing.map(x => row(x, <button className="btn sm" disabled={busy || running || !d.writable} onClick={() => run(async () => { await api.ocrInstall([x.lang]); state.reload() })}>{t('ocrLangInstall')}</button>))}
            <span className="small muted break">{t('ocrLangSource', d.source)}</span>
          </div>
        </>
      }}</Load>
    </section>
  )
}
