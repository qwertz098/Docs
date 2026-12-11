// Where documents come from: mailboxes (IMAP, standalone only) and folders (scanner share, WebDAV cloud folder).
import { useEffect, useState } from 'react'
import { api, type Mailbox, type Source } from '../api'
import { changed } from '../App'
import { t } from '../i18n'
import { afterUndo, fmtDate, toast } from '../ui'

const emptyBox = { name: '', host: '', port: '', security: 'ssl', username: '', password: '', folder: 'INBOX', only_keyword: '', interval_min: 15, read_only: true, sync_tags: true, store_mail: true, mark_filed: true, filed_keyword: 'DocsFiled', enabled: false }
const emptySrc = { name: '', kind: 'folder', path: '/consume', username: '', password: '', recursive: true, subfolder_tags: true, tags: '', after: 'move', interval_min: 5, enabled: false }

function BoxForm({ init, onSaved }: { init?: Mailbox; onSaved: () => void }) {
  const [b, setB] = useState<Record<string, unknown>>(init ? { ...init, password: '', only_keyword: init.only_keyword ?? '', port: init.port } : { ...emptyBox })
  const f = (k: string, label: string, type = 'text', hint?: string) => (
    <label className="f">{label}<input className="field" type={type} value={String(b[k] ?? '')} placeholder={hint} onChange={e => setB({ ...b, [k]: type === 'number' ? Number(e.target.value) : e.target.value })} /></label>
  )
  const c = (k: string, label: string) => <label className="check"><input type="checkbox" checked={!!b[k]} onChange={e => setB({ ...b, [k]: e.target.checked })} />{label}</label>
  return (
    <form className="card col" onSubmit={async e => {
      e.preventDefault()
      try { await api.saveMailbox({ ...b, port: b.port ? Number(b.port) : null, password: b.password || null, only_keyword: b.only_keyword || null }); toast(t('saved')); onSaved() } catch (err) { toast(`${t('error')}: ${(err as Error).message}`) }
    }}>
      <div className="kv">
        {f('name', t('name'))}{f('host', t('host'), 'text', 'imap.example.org')}
        {f('username', t('user'))}{f('password', t('password'), 'password', init ? t('passwordKeep') : '')}
        {f('folder', t('folder'), 'text', 'INBOX/Belege')}{f('only_keyword', t('onlyKeyword'), 'text', 'Docs')}
        {f('interval_min', t('interval'), 'number')}{f('filed_keyword', t('filedKeyword'))}
      </div>
      <div className="small muted">{t('folderHint')}</div>
      <div className="row">{c('read_only', t('readOnly'))}{c('mark_filed', t('markFiled'))}{c('sync_tags', t('syncTags'))}{c('store_mail', t('storeMail'))}{c('enabled', t('enabled'))}</div>
      <div className="row"><button className="btn primary">{t('save')}</button></div>
    </form>
  )
}

function SourceForm({ init, onSaved }: { init?: Source; onSaved: () => void }) {
  const [x, setX] = useState<Record<string, unknown>>(init ? { ...init, password: '', tags: init.tags.join(', ') } : { ...emptySrc })
  const f = (k: string, label: string, type = 'text', hint?: string) => (
    <label className="f">{label}<input className="field" type={type} value={String(x[k] ?? '')} placeholder={hint} onChange={e => setX({ ...x, [k]: type === 'number' ? Number(e.target.value) : e.target.value })} /></label>
  )
  const c = (k: string, label: string) => <label className="check"><input type="checkbox" checked={!!x[k]} onChange={e => setX({ ...x, [k]: e.target.checked })} />{label}</label>
  return (
    <form className="card col" onSubmit={async e => {
      e.preventDefault()
      try { await api.saveSource({ ...x, password: x.password || null, tags: String(x.tags ?? '').split(',').map(s => s.trim()).filter(Boolean) }); toast(t('saved')); onSaved() } catch (err) { toast(`${t('error')}: ${(err as Error).message}`) }
    }}>
      <div className="kv">
        {f('name', t('name'))}
        <label className="f">{t('kind')}<select className="field" value={String(x.kind)} onChange={e => setX({ ...x, kind: e.target.value, path: e.target.value === 'webdav' ? 'https://cloud.example.org/remote.php/dav/files/me/Scans/' : '/consume' })}>
          <option value="folder">{t('kindFolder')}</option><option value="webdav">{t('kindWebdav')}</option><option value="m365" disabled>Microsoft 365 ({t('planned')})</option>
        </select></label>
        {f('path', x.kind === 'webdav' ? 'URL' : t('path'))}
        {f('tags', t('tags'), 'text', 'Scanner, Post')}
        {x.kind === 'webdav' && f('username', t('user'))}
        {x.kind === 'webdav' && f('password', t('password'), 'password', init ? t('passwordKeep') : '')}
        <label className="f">{t('afterImport')}<select className="field" value={String(x.after)} onChange={e => setX({ ...x, after: e.target.value })}>
          <option value="move">{t('afterMove')}</option><option value="delete">{t('afterDelete')}</option><option value="keep">{t('afterKeep')}</option>
        </select></label>
        {f('interval_min', t('interval'), 'number')}
      </div>
      <div className="row">{c('recursive', t('recursive'))}{c('subfolder_tags', t('subfolderTags'))}{c('enabled', t('enabled'))}</div>
      <div className="row"><button className="btn primary">{t('save')}</button></div>
    </form>
  )
}

type Inbox = { domain: string; senders: Record<string, string[]>; require_sender: boolean }
type Tried = { user: string | null; space?: string | null; tags: string[]; unknown: string[]; corrected: Record<string, string> }

function MailIn() {
  const [link, setLink] = useState<{ link?: string | null; code: string; mail_domain: string } | null>(null)
  const [cfg, setCfg] = useState<Inbox | null>(null)
  const [me, setMe] = useState<{ id: string; login: string } | null>(null)
  const [senders, setSenders] = useState('')
  const [addr, setAddr] = useState('')
  const [tried, setTried] = useState<Tried | null>(null)
  const call = async <T,>(method: string, path: string, body?: unknown): Promise<T> => {
    const r = await fetch(`/api/v1${path}`, { method, headers: body ? { 'Content-Type': 'application/json' } : undefined, body: body ? JSON.stringify(body) : undefined })
    if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail ?? r.statusText)
    return r.json()
  }
  const load = async () => {
    const [l, c, m] = await Promise.all([call<typeof link>('GET', '/intake-link'), call<Inbox>('GET', '/inbox'), call<{ id: string; login: string }>('GET', '/me')])
    setLink(l); setCfg(c); setMe(m); setSenders((c.senders[m.id] ?? []).join(', '))
  }
  useEffect(() => { load().catch(() => undefined) }, [])
  if (!cfg || !me || !link) return null
  const save = async () => {
    try { await call('POST', '/inbox', { ...cfg, senders: { ...cfg.senders, [me.id]: senders.split(/[,\s]+/).filter(Boolean) } }); toast(t('saved')); load() } catch (e) { toast(`${t('error')}: ${(e as Error).message}`) }
  }
  const example = `versicherung+auto+${me.login}@${cfg.domain || 'docs.example.com'}`
  return (
    <div className="col">
      <h2>{t('mailInTitle')}</h2>
      <div className="small muted">{t('mailInHint')}</div>
      <div className="card col" style={{ gap: 8 }}>
        <b>{t('intakeLink')}</b>
        {link.link ? (
          <div className="row"><input className="field grow mono" readOnly value={link.link} onFocus={e => e.target.select()} aria-label={t('intakeLink')} />
            <button className="btn sm" onClick={async () => { try { await navigator.clipboard.writeText(link.link!); toast(t('copied')) } catch { /* select instead */ } }}>{t('copy')}</button>
            <button className="btn sm ghost" onClick={() => afterUndo(t('intakeRotateToast'), 'intake-link', async () => { await call('POST', '/intake-link'); load() })}>{t('intakeRotate')}</button></div>
        ) : <div className="small muted">{t('intakeNoUrl')}</div>}
      </div>
      <div className="card col" style={{ gap: 8 }}>
        <b>{t('mailInAddress')}</b>
        <div className="row">
          <label className="f">{t('mailInDomain')}<input className="field" style={{ width: 240 }} value={cfg.domain} placeholder="docs.example.com" onChange={e => setCfg({ ...cfg, domain: e.target.value })} /></label>
          <label className="f grow">{t('mailInSenders')}<input className="field" value={senders} placeholder="ich@example.org, @firma.de" onChange={e => setSenders(e.target.value)} /></label>
          <button className="btn primary" onClick={save}>{t('save')}</button>
        </div>
        <div className="small muted">{t('mailInExample')} <code>{example}</code></div>
        <form className="row" onSubmit={async e => { e.preventDefault(); setTried(await call<Tried>('POST', '/inbox/try', { address: addr || example })) }}>
          <input className="field grow mono" value={addr} placeholder={example} onChange={e => setAddr(e.target.value)} aria-label={t('mailInTry')} />
          <button className="btn sm">{t('mailInTry')}</button>
        </form>
        {tried && <div className="row small" style={{ gap: 6 }}>
          <span className={tried.user ? '' : 'warn-text'}>→ {tried.user ?? t('mailNoPerson')}{tried.space ? ` · ${tried.space}` : ''}</span>
          {tried.tags.map(x => <span key={x} className="chip small">{x}</span>)}
          {Object.entries(tried.corrected).map(([a, b]) => <span key={a} className="muted">{a} → {b}</span>)}
          {tried.unknown.map(x => <span key={x} className="chip small warn">{x}? ({t('mailInSuggested')})</span>)}
        </div>}
      </div>
    </div>
  )
}

export function SourcesPage({ mailAllowed }: { mailAllowed: boolean }) {
  const [boxes, setBoxes] = useState<Mailbox[]>([])
  const [srcs, setSrcs] = useState<Source[]>([])
  const [form, setForm] = useState<string | null>(null)
  const load = async () => { setBoxes((await api.mailboxes()).items); setSrcs((await api.sources()).items); setForm(null) }
  useEffect(() => { load() }, [])
  const run = async (fn: () => Promise<unknown>) => { try { const r = await fn(); toast(JSON.stringify(r)); changed(); load() } catch (e) { toast(`${t('error')}: ${(e as Error).message}`) } }
  return (
    <section className="col" style={{ gap: 22, maxWidth: 980 }}>
      {/* shown as a tab in Settings */}
      <MailIn />
      <div className="col">
        <div className="row"><h2 className="grow">{t('folderSources')}</h2><button className="btn" onClick={() => setForm('src-new')}>+ {t('newSource')}</button></div>
        <div className="small muted">{t('folderSourcesHint')}</div>
        {form === 'src-new' && <SourceForm onSaved={load} />}
        {srcs.map(x => form === x.id ? <SourceForm key={x.id} init={x} onSaved={load} /> : (
          <div key={x.id} className="card row">
            <b>{x.name}</b><span className="muted small grow">{x.kind} · {x.path} · {x.enabled ? t('on') : t('off')}{x.last_run_at ? ` · ${t('lastRun')} ${fmtDate(x.last_run_at)}` : ''}{x.last_error ? ` · ${x.last_error}` : ''}</span>
            <button className="btn" onClick={() => run(() => api.runSource(x.id))}>{t('fetch')}</button>
            <button className="btn ghost" onClick={() => setForm(x.id)}>{t('edit')}</button>
          </div>
        ))}
      </div>
      <div className="col">
        <div className="row"><h2 className="grow">{t('mailboxes')}</h2>{mailAllowed && <button className="btn" onClick={() => setForm('box-new')}>+ {t('newMailbox')}</button>}</div>
        {!mailAllowed && <div className="muted">{t('erpMail')}</div>}
        {form === 'box-new' && <BoxForm onSaved={load} />}
        {boxes.map(b => form === b.id ? <BoxForm key={b.id} init={b} onSaved={load} /> : (
          <div key={b.id} className="card row">
            <b>{b.name}</b><span className="muted small grow">{b.host} · {b.folder}{b.only_keyword ? ` · ${b.only_keyword}` : ''} · {b.read_only ? t('readOnly') : ''} {b.enabled ? t('on') : t('off')}{b.last_error ? ` · ${b.last_error}` : ''}</span>
            <button className="btn" onClick={() => run(() => api.testMailbox(b.id))}>{t('test')}</button>
            <button className="btn" onClick={() => run(() => api.fetchMailbox(b.id))}>{t('fetch')}</button>
            <button className="btn ghost" onClick={() => setForm(b.id)}>{t('edit')}</button>
          </div>
        ))}
        <div className="small muted">{t('m365Hint')}</div>
      </div>
    </section>
  )
}
