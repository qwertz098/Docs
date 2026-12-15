// One dialog for the whole app, on the native <dialog>: modal (the page behind is inert, so focus stays inside),
// Esc closes, a click on the dimmed background closes, and focus goes back to where it was. Also used for the bottom
// sheets on the phone (`sheet`), the large viewer, and the confirm/prompt questions below.
import { useEffect, useRef, useState, useSyncExternalStore, type ReactNode } from 'react'
import { t } from '../i18n'

/** Close a dialog holding unsaved work only after asking (Esc, the dimmed background, its own Close or Cancel). */
export async function closeAsking(dirty: boolean, onClose: () => void) {
  if (!dirty || await confirmDialog(t('dlgDiscardQ'), { ok: t('discard'), danger: true })) onClose()
}

export function Dialog({ label, onClose, className = '', children, closable = true, labelledBy, dirty = false }: {
  label?: string; labelledBy?: string; onClose: () => void; className?: string; children: ReactNode; closable?: boolean
  /** It holds work not saved yet: closing asks first. */
  dirty?: boolean
}) {
  const ref = useRef<HTMLDialogElement>(null)
  const close = useRef(onClose)
  const dirtyRef = useRef(dirty)
  useEffect(() => { close.current = () => void closeAsking(dirtyRef.current, onClose); dirtyRef.current = dirty })
  useEffect(() => {
    const d = ref.current
    if (!d) return
    const before = document.activeElement as HTMLElement | null
    if (!d.open) { try { d.showModal() } catch { d.setAttribute('open', '') } }
    const overflow = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    // The element marked data-autofocus, else the first field (or the dialog itself) gets the focus.
    const first = d.querySelector<HTMLElement>('[data-autofocus]') ?? d.querySelector<HTMLElement>('[autofocus], input:not([type=hidden]), select, textarea')
    ;(first ?? d).focus()
    return () => {
      if (d.open) d.close()
      document.body.style.overflow = overflow
      if (before && document.contains(before)) before.focus()
    }
  }, [])
  return (
    <dialog ref={ref} className={`dlg ${className}`} aria-label={label} aria-labelledby={labelledBy} tabIndex={-1}
      onCancel={e => { e.preventDefault(); if (closable) close.current() }}
      onClick={e => { if (closable && e.target === ref.current) close.current() }}>
      {children}
    </dialog>
  )
}

// --- confirm and prompt as promises, shown by <DialogHost/> in the shell --------------------------------------------
export type Choice = { value: string; label: string; danger?: boolean }
type Ask = { id: number; kind: 'confirm' | 'prompt' | 'choose'; title: string; text?: string; ok: string; danger?: boolean; value?: string; choices?: Choice[]; resolve: (v: string | null) => void }
let current: Ask | null = null
let seq = 0
const subs = new Set<() => void>()
const set = (a: Ask | null) => { current = a; subs.forEach(f => f()) }

/** Ask yes/no; resolves true on OK. */
export function confirmDialog(title: string, opts: { text?: string; ok?: string; danger?: boolean } = {}): Promise<boolean> {
  return new Promise(resolve => set({ id: ++seq, kind: 'confirm', title, text: opts.text, ok: opts.ok ?? t('ok'), danger: opts.danger, resolve: v => resolve(v !== null) }))
}

/** Ask for a line of text (e.g. the name of a view); resolves null on cancel. */
export function promptDialog(title: string, value = '', ok = t('save')): Promise<string | null> {
  return new Promise(resolve => set({ id: ++seq, kind: 'prompt', title, value, ok, resolve }))
}

/** Ask with several answers (buttons, the first is the default); resolves the chosen value, null on cancel. */
export function chooseDialog(title: string, choices: Choice[], text?: string): Promise<string | null> {
  return new Promise(resolve => set({ id: ++seq, kind: 'choose', title, text, ok: '', choices, resolve }))
}

export function DialogHost() {
  const a = useSyncExternalStore(cb => { subs.add(cb); return () => subs.delete(cb) }, () => current)
  if (!a) return null
  return <AskDialog key={a.id} a={a} />
}

function AskDialog({ a }: { a: Ask }) {
  const [value, setValue] = useState(a.value ?? '')
  const done = (v: string | null) => { set(null); a.resolve(v) }
  return (
    <Dialog labelledBy="ask-title" onClose={() => done(null)} className="ask">
      <form className="col" method="dialog" onSubmit={e => { e.preventDefault(); if (a.kind === 'prompt' && !value.trim()) return; done(a.kind === 'prompt' ? value.trim() : 'ok') }}>
        <h2 id="ask-title">{a.title}</h2>
        {a.text && <p className="muted" style={{ margin: 0, whiteSpace: 'pre-wrap' }}>{a.text}</p>}
        {a.kind === 'prompt' && <input className="field" autoFocus value={value} onChange={e => setValue(e.target.value)} aria-labelledby="ask-title" />}
        <div className="row dlg-actions">
          <button type="button" className="btn ghost" onClick={() => done(null)}>{t('cancel')}</button>
          {a.kind === 'choose'
            ? a.choices?.map((c, i) => <button key={c.value} type="button" className={`btn ${i === 0 ? 'primary' : ''} ${c.danger ? 'danger' : ''}`} autoFocus={i === 0} onClick={() => done(c.value)}>{c.label}</button>)
            : <button className={`btn primary ${a.danger ? 'danger-fill' : ''}`} autoFocus={a.kind === 'confirm'}>{a.ok}</button>}
        </div>
      </form>
    </Dialog>
  )
}
