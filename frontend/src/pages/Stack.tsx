// The unsorted stack: one document at a time, suggestions as chips, decided with three large buttons (or keys).
// No gestures and no animation (owner, 2026-12-12: "Die Animation ist das Problem."): a decision replaces the card at
// once with the next document, which was fetched ahead together with its page picture at the size the screen needs;
// the server call runs behind it, with Undo in the message, and puts the document back if it fails.
// Filing takes only the suggestions that were found for sure (an e-invoice's structured data always are), with the
// currency of a taken amount; those marked "please check" stay open until the person takes them. Undo after filing puts the document back and empties what filing filled in.
// The page is a fixed screen: nothing scrolls (on a phone nothing may move under the finger). On a narrow card the
// details are a line of values and a row of chips – the document's tags and the suggested ones, as many as the real
// width holds (one row on a phone, two on a wider card when its height allows); everything else opens in a sheet.
// Keys act only when the focus is on the card or on the page itself (never on a link, button or field).
// A proposed page rotation ("page 1 is upside down"), "looks like …" (a possible duplicate) and "incomplete scan" (all
// pages also in another document) take one line on a narrow card; "Pages" turns or splits pages (the original stays as
// it is). Buttons only.
// Correspondent, type, date and amount always have a tile (owner, 2026-12-14): without a suggestion or a value an empty
// dashed one ("+ Correspondent") that opens the field. Above the tiles the document's space (only for people who may
// write in more than one; a move renews the suggestions for the new space) and the object of its space (its tag).
// On a narrow card all of this is in the Details sheet.
import { memo, useCallback, useEffect, useLayoutEffect, useReducer, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, pageUrl, thumbUrl, type DocDetail, type Obj, type Suggestion, type Tag, type TagSug } from '../api'
import { Dialog } from '../components/Dialog'
import { uploadFiles } from '../lib/uploadFiles'
import { CustomFields } from '../components/CustomFields'
import { Viewer } from '../components/Viewer'
import { DupList, IncompleteList, PagesDialog, RotateHint } from '../components/Pages'
import { hasPages } from '../lib/pages'
import { SuggestChip, TagChip, TagEditor } from '../components/Tags'
import { WhyList } from '../components/Why'
import { DeadlineList } from '../components/Deadlines'
import { ErrorBox } from '../components/Load'
import { changed, useChanged } from '../lib/events'
import { einvoiceOf, fmtDate, isLocked, removeTag, shortcutAllowed, typeName, viewFile } from '../lib/docs'
import { EInvoiceTable } from '../components/EInvoice'
import { editAmount, fmtAmount, parseAmount, splitCurrency } from '../lib/format'
import { useLoad, usePageTitle, useStored } from '../lib/hooks'
import { isSwipe, swipeStartOk } from '../lib/browse'
import { chipsFit, previewWidth, stackFrom, stackOrder } from '../lib/stack'
import { readOnlyIn, writableSpaces } from '../lib/space'
import { useMe } from '../lib/session'
import { quietUndo, dismiss, toast, toastError, undoLast } from '../lib/toast'
import { t, tMaybe, type Key } from '../i18n'
import { TodoQuick } from '../components/Todos'
import { useTodoConnection } from '../lib/opentodo'
import { Icon, ICON } from '../components/Icon'


// The last ones come from an e-invoice only (its structured data: net and tax amount, the seller's VAT ID, references)
const FACTS: [string, Key][] = [['amount', 'amount'], ['due_date', 'due'], ['doc_date', 'date'], ['doc_type', 'type'], ['correspondent', 'correspondent'], ['invoice_number', 'invoiceNo'], ['iban', 'iban'],
  ['net_amount', 'eiNetAmount'], ['tax_amount', 'eiTaxAmount'], ['vat_id', 'eiVatId'], ['buyer_reference', 'eiBuyerRef'], ['order_reference', 'eiOrderRef']]
const IN_FIELDS = ['invoice_number', 'iban', 'net_amount', 'tax_amount', 'vat_id', 'buyer_reference', 'order_reference']
const AMOUNTS = ['amount', 'net_amount', 'tax_amount']
const DATE_KEYS = ['doc_date', 'due_date']
/** These always have a tile (empty and dashed without a suggestion or a value), with their short names. */
const ALWAYS: Record<string, Key> = { correspondent: 'stackPartner', doc_type: 'type', doc_date: 'date', amount: 'amount' }
/** From this width of the stack's area on, the details stand next to the page; below, they fold into a sheet. */
const WIDE = 860

/** The value as it is typed: amounts in the language's form (486,20), dates as ISO for the date field. */
function editValue(key: string, v: unknown): string {
  if (v == null) return ''
  if (AMOUNTS.includes(key) && !Number.isNaN(Number(v))) return editAmount(Number(v))
  return String(v)
}

/** `currency`: the document's, else the suggested one (an amount without a currency is shown as euro, as before). */
function factValue(key: string, v: unknown, currency?: string | null) {
  if (AMOUNTS.includes(key)) return fmtAmount(Number(v), currency || 'EUR')
  if (key.endsWith('date')) return fmtDate(String(v))
  if (key === 'doc_type') return typeName(String(v))
  return String(v)
}

type Named = { id: string; name: string; code?: string | null }
let namesCache: Promise<{ types: Named[]; corrs: Named[] }> | null = null
const names = () => (namesCache ??= Promise.all([api.docTypes(), api.correspondents()]).then(([a, b]) => ({ types: a.items, corrs: b.items })).catch(e => { namesCache = null; throw e }))
/** The objects (house, car …) of all readable spaces: fetched once while the stack is open. */
let objectsCache: Promise<Obj[]> | null = null
const objectList = () => (objectsCache ??= api.objects().then(r => r.items).catch(e => { objectsCache = null; throw e }))

// --- documents fetched ahead: the details and the page picture of the next ones, so a decision shows the next at once --
const docs = new Map<string, DocDetail>()
const loading = new Map<string, Promise<DocDetail>>()
const pictures = new Map<string, HTMLImageElement>()
const listeners = new Set<() => void>()

/** The picture of a document's page `n` (first by default) at width `w` (none for files without pages: the stored
 *  preview then). */
function pictureOf(d: DocDetail, w: number, n = 1): string | null {
  const main = viewFile(d)  // a web page or an Office file: the PDF the renderer made of it
  if (!main || isLocked(d)) return null  // a PDF that needs its password has no pages until a person opens it
  return main.content_type === 'application/pdf' || main.content_type.startsWith('image/') ? pageUrl(d.id, n, w, d.rotation?.[String(n)] ?? 0) : null
}

/** How many pages the card can flip through (a PDF's pages; a picture is one). */
function pageCount(d: DocDetail): number {
  const main = viewFile(d)
  return main && !isLocked(d) && main.content_type === 'application/pdf' ? Math.max(1, main.pages ?? 1) : 1
}

function fetchDoc(id: string, w: number): Promise<DocDetail> {
  let p = loading.get(id)
  if (!p) {
    p = api.get(id).then(d => { docs.set(id, d); listeners.forEach(f => f()); return d })
    p.catch(() => loading.delete(id))
    loading.set(id, p)
  }
  // The page picture too, decoded ahead, at the width the card shows it (the same URL, so the browser cache serves it).
  p.then(d => {
    const src = pictureOf(d, w)
    if (!src || pictures.has(src)) return
    const img = new Image()
    img.src = src
    img.decode().catch(() => undefined)
    pictures.set(src, img)
    if (pictures.size > 12) pictures.delete(pictures.keys().next().value!)
  }).catch(() => undefined)
  return p
}

function forget(id: string) { docs.delete(id); loading.delete(id) }

/** Edit one value: ↵ or leaving the field saves, Esc cancels. */
function FactEdit({ k, label, value, onSave, onCancel }: { k: string; label: string; value: string; onSave: (v: string) => void; onCancel: () => void }) {
  const [v, setV] = useState(value)
  const [opts, setOpts] = useState<{ types: Named[]; corrs: Named[] }>({ types: [], corrs: [] })
  const done = useRef(false)
  useEffect(() => { names().then(setOpts).catch(() => undefined) }, [])
  const finish = (save: boolean) => { if (done.current) return; done.current = true; if (save && v !== value) onSave(v); else onCancel() }
  const common = {
    autoFocus: true, className: 'field', value: v, 'aria-label': label,
    onKeyDown: (e: React.KeyboardEvent) => { if (e.key === 'Enter') { e.preventDefault(); finish(true) } else if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); finish(false) } },
    onBlur: () => finish(true),
  }
  if (k === 'doc_type') return (
    <select {...common} onChange={e => setV(e.target.value)}>
      <option value="">–</option>
      {opts.types.map(x => <option key={x.id} value={x.code ?? x.name}>{typeName(x.code, x.name)}</option>)}
    </select>
  )
  return <>
    <input {...common} type={DATE_KEYS.includes(k) ? 'date' : 'text'} inputMode={k === 'amount' ? 'decimal' : undefined}
      list={k === 'correspondent' ? 'corr-names' : undefined} onChange={e => setV(e.target.value)} />
    {k === 'correspondent' && <datalist id="corr-names">{opts.corrs.map(x => <option key={x.id} value={x.name} />)}</datalist>}
  </>
}

type How = 'file' | 'later' | 'trash'
type Edit = { apply: (keys: string[]) => void; save: (k: string, v: string) => void; addTag: (name: string, group?: string | null) => void; removeTag: (name: string) => void
  set: (d: DocDetail) => void; pages: () => void; trash: () => void; gone: (id: string) => void; back: (id: string) => void
  move: (spaceId: string) => void; object: (to: Obj | null, from: Obj | null) => void }

/** What a document offers: its sure and unsure suggestions, and what is already filled in. */
function factsOf(d: DocDetail) {
  const sug = d.suggestions ?? {}
  const tagSugs = ((sug.tags as TagSug[] | undefined) ?? []).filter(s => !d.tags.some(x => x.name.toLowerCase() === s.name.toLowerCase()))
  const facts = FACTS.filter(([k]) => sug[k] && !Array.isArray(sug[k]))
  // the tiles: the suggested values, and correspondent, type, date and amount always
  const tiles = FACTS.filter(([k]) => (sug[k] && !Array.isArray(sug[k])) || k in ALWAYS)
  const current = (k: string): unknown => IN_FIELDS.includes(k) ? d.fields?.[k] : (d as unknown as Record<string, unknown>)[k]
  const hasOwn = (k: string) => { const v = current(k); return v != null && v !== '' }
  const applied = (k: string) => hasOwn(k) && String(current(k)) === String((sug[k] as Suggestion).value)
  const currency = d.currency || String((sug.currency as Suggestion | undefined)?.value ?? '') || null
  return { sug, tagSugs, facts, tiles, current, hasOwn, applied, currency }
}

/** The object of the document's space it belongs to (by the object's tag), if any. */
const objectOf = (d: DocDetail, objs: Obj[]) => objs.find(o => o.space_id === d.space_id && d.tags.some(x => (o.tag_id ? x.id === o.tag_id : x.name.toLowerCase() === o.tag?.toLowerCase())))

/** Space and object in one compact row: the space only for people who may write in more than one (choosing another
 * moves the document), the object only when the document's space has objects (choosing one sets its tag). */
function AssignRow({ d, edit }: { d: DocDetail; edit: Edit }) {
  const me = useMe()
  const [objs, setObjs] = useState<Obj[]>([])
  useEffect(() => { objectList().then(setObjs).catch(() => undefined) }, [])
  const spaces = writableSpaces(me?.spaces)
  const canMove = spaces.length > 1 && spaces.some(s => s.id === d.space_id)
  const here = readOnlyIn(me?.spaces, d.space_id) ? [] : objs.filter(o => o.space_id === d.space_id && o.tag)
  const obj = objectOf(d, here)
  if (!canMove && !here.length) return null
  return (
    <div className="stack-assign">
      {canMove && (
        <label className="pick"><span className="small muted">{t('stackSpace')}</span>
          <select className="field" value={d.space_id ?? ''} onChange={e => edit.move(e.target.value)}>
            {spaces.map(s => <option key={s.id} value={s.id}>{s.name}</option>)}
          </select>
        </label>
      )}
      {here.length > 0 && (
        <label className="pick"><span className="small muted">{t('stackObject')}</span>
          <select className="field" value={obj?.id ?? ''} onChange={e => edit.object(here.find(o => o.id === e.target.value) ?? null, obj ?? null)}>
            <option value="">{t('stackNoObject')}</option>
            {here.map(o => <option key={o.id} value={o.id}>{o.name}</option>)}
          </select>
        </label>
      )}
    </div>
  )
}

/** The values, tags, tag suggestions and their reasons: on a wide card next to the page, on a narrow one in the sheet. */
function Details({ d, pool, edit, focusTags, onFields }: { d: DocDetail; pool: Tag[]; edit: Edit; focusTags?: boolean; onFields?: () => void }) {
  const { sug, tagSugs, tiles, current, hasOwn, applied, currency } = factsOf(d)
  const [editing, setEditing] = useState<string | null>(null)
  const todo = !!useTodoConnection()  // OpenTodo: a small "Task" next to the pages, never a fourth big button
  const pagesOk = hasPages(d) && !isLocked(d)
  return <>
    <RotateHint d={d} set={edit.set} compact />
    {(d.incomplete?.length ?? 0) > 0 && <div className="dup-box"><IncompleteList d={d} set={edit.set} onGone={edit.gone} onBack={edit.back} /></div>}
    {(d.duplicates?.length ?? 0) > 0 && <div className="dup-box"><DupList d={d} set={edit.set} onTrash={edit.trash} /></div>}
    <AssignRow d={d} edit={edit} />
    {tiles.length > 0 && (
      <div className="facts">
        {tiles.map(([k, label]) => {
          const sg = sug[k] as Suggestion | undefined
          const own = hasOwn(k)
          const title = t(label)
          const cls = `fact ${own ? 'applied' : ''} ${!sg ? '' : sg.check === 'found' ? 'found' : 'tocheck'}`
          if (editing === k) return (
            <div key={k} className={`${cls} editing`}>
              <div className="small muted">{title}</div>
              <FactEdit k={k} label={title} value={editValue(k, own ? current(k) : sg?.value)} onSave={v => { setEditing(null); edit.save(k, v) }} onCancel={() => setEditing(null)} />
            </div>
          )
          // no suggestion: the own value (a click changes it), or an empty tile that opens the field
          if (!sg) return own ? (
            <div key={k} className={cls}>
              <button type="button" className="fact-main" onClick={() => setEditing(k)} aria-label={`${title}: ${factValue(k, current(k), currency)} – ${t('edit')}`}>
                <span className="small muted fact-label">{title}</span>
                <span className="v">{factValue(k, current(k), currency)}</span>
              </button>
              <button type="button" className="fact-edit" aria-label={`${title}: ${t('edit')}`} title={t('edit')} onClick={() => setEditing(k)}>✎</button>
            </div>
          ) : (
            <button key={k} type="button" className="fact empty" onClick={() => setEditing(k)} aria-label={t('stackSetValue', title)}>
              <span className="v">+ {t(ALWAYS[k])}</span>
            </button>
          )
          const shown = factValue(k, own ? current(k) : sg.value, currency)
          return (
            <div key={k} className={cls}>
              <button type="button" className="fact-main" onClick={() => (own ? setEditing(k) : edit.apply([k]))}
                aria-label={`${title}: ${shown} – ${own ? t('edit') : t('apply')}`}>
                <span className="small muted fact-label">{title}</span>
                <span className="v">{shown}</span>
                {own && !applied(k)
                  ? <span className="ok">✎ {t('src_user')}</span>
                  : <span className={sg.check === 'found' ? 'ok' : 'chk'}>{sg.source === 'einvoice' ? `✓ ${t('eiFound')}` : sg.source === 'receipt_qr' ? `✓ ${t('rcFound')}` : sg.check === 'found' ? `✓ ${t('found')}` : `? ${t('check')}`}{sg.source === 'llm' ? ' · ✦' : ''}</span>}
              </button>
              <button type="button" className="fact-edit" aria-label={`${title}: ${t('edit')}`} title={t('edit')} onClick={() => setEditing(k)}>✎</button>
            </div>
          )
        })}
      </div>
    )}
    <TagEditor tags={d.tags} pool={pool} onAdd={edit.addTag} onRemove={edit.removeTag} autoFocus={focusTags} />
    {tagSugs.length > 0 && (
      <div className="tag-row">
        <span className="group">{t('suggestions')}</span>
        {tagSugs.slice(0, 9).map((s, i) => <SuggestChip key={s.name} s={s} index={i + 1} onTake={() => edit.addTag(s.name, s.group)} />)}
      </div>
    )}
    <WhyList sug={sug} />
    {(d.deadlines?.length ?? 0) > 0 && <DeadlineList docId={d.id} spaceId={d.space_id} items={d.deadlines!} readOnly={false} compact onChange={items => edit.set({ ...d, deadlines: items })} />}
    {(pagesOk || todo) && <div className="row">
      {pagesOk && <button type="button" className="btn sm" onClick={edit.pages} title={t('pgPagesHint')}>⧉ {t('pgPages')}</button>}
      {todo && <TodoQuick id={d.id} />}
    </div>}
    {onFields && (d.custom_fields?.length ?? 0) > 0 && (
      <button type="button" className="chip stack-cf" onClick={onFields}>
        ✎ {t('cfTitle')} · {t('cfSet', d.custom_fields!.filter(c => c.value != null).length, d.custom_fields!.length)}
      </button>
    )}
  </>
}

/** A page of the document: the small stored preview at once, the page picture at the card's size over it once it is
 *  there. A document of several pages shows "2 / 3" with ‹ › below the picture; Page Up / Page Down flip too (owner
 *  2026-12-17: Seitenzahl + Blättern; on the phone ← → stay for the results, the stack's swipes for its decisions). */
function Page({ d, w, onOpen, onRatio, full = false, onFull }: {
  d: DocDetail; w: number; onOpen: () => void; onRatio?: (r: number) => void
  /** On the phone: the page at full width (its picture scrolls) instead of whole, and the button that switches. */
  full?: boolean; onFull?: (on: boolean) => void
}) {
  const total = pageCount(d)
  const [n, setN] = useState(1)
  const src = pictureOf(d, w, n)
  const [loaded, setLoaded] = useState<string | null>(() => src && pictures.get(src)?.complete ? src : null)
  const ready = !!src && (loaded === src || !!pictures.get(src)?.complete)
  const [shown, setShown] = useState<string | null>(null)  // the last picture shown: stays while the next one loads
  const scroller = useRef<HTMLDivElement>(null)
  useEffect(() => { scroller.current?.scrollTo(0, 0) }, [n, full])
  const flip = (to: number) => setN(Math.min(total, Math.max(1, to)))
  useEffect(() => {
    if (total < 2) return
    const onKey = (e: KeyboardEvent) => {
      if (e.key !== 'PageDown' && e.key !== 'PageUp') return
      const el = e.target as HTMLElement | null
      if (el?.closest('input, textarea, select, [contenteditable="true"], dialog') || document.querySelector('dialog[open]')) return
      e.preventDefault()
      setN(x => Math.min(total, Math.max(1, x + (e.key === 'PageDown' ? 1 : -1))))
    }
    document.addEventListener('keydown', onKey)
    return () => document.removeEventListener('keydown', onKey)
  }, [total])
  // the next pages decoded ahead, so flipping shows them at once
  useEffect(() => {
    for (const k of [n + 1, n - 1]) {
      const next = k >= 1 && k <= total ? pictureOf(d, w, k) : null
      if (next && !pictures.has(next)) { const i = new Image(); i.decoding = 'async'; i.src = next; pictures.set(next, i) }
    }
  }, [d, w, n, total])
  return (
    <div className="stack-pages">
      {onFull && <button type="button" className="btn icon stack-fit" aria-pressed={full} onClick={() => onFull(!full)} title={t(full ? 'stackFullHeight' : 'stackFullWidth')} aria-label={t(full ? 'stackFullHeight' : 'stackFullWidth')}>
        <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={full ? 'M12 4v16M8 8l4-4 4 4M8 16l4 4 4-4' : 'M4 12h16M8 8l-4 4 4 4M16 8l4 4-4 4'} /></svg></button>}
      <div className={`stack-shot${full ? ' full' : ''}`} ref={scroller}>
      <button type="button" className="pages-col stack-page" onClick={onOpen} title={t('enlarge')} aria-label={`${t('enlarge')}: ${d.title}${total > 1 ? ` · ${t('pgPosLabel', n, total)}` : ''}`}>
        {!ready && n === 1 && !shown && <img className="thumb-under" src={thumbUrl(d.id, d.rotation?.['1'] ?? 0)} alt="" draggable={false} onError={e => { (e.target as HTMLImageElement).style.visibility = 'hidden' }} />}
        {!ready && shown && shown !== src && <img className="thumb-under" src={shown} alt="" draggable={false} />}
        {src && <img key={src} className={ready ? 'page' : 'page loading'} src={src} alt="" draggable={false} decoding="async" onLoad={e => {
          setLoaded(src); setShown(src)
          const i = e.currentTarget
          if (n === 1 && i.naturalWidth && i.naturalHeight) onRatio?.(i.naturalWidth / i.naturalHeight)
        }} />}
      </button>
      </div>
      {total > 1 && (
        <div className="page-flip" role="group" aria-label={t('pgPosLabel', n, total)} data-testid="page-flip">
          <button type="button" className="btn sm" disabled={n <= 1} onClick={() => flip(n - 1)} aria-label={t('pgPrev')} title={`${t('pgPrev')} (${t('keyPageUp')})`}>‹</button>
          <span className="small mono" aria-live="polite" data-testid="page-pos">{t('pgPos', n, total)}</span>
          <button type="button" className="btn sm" disabled={n >= total} onClick={() => flip(n + 1)} aria-label={t('pgNext')} title={`${t('pgNext')} (${t('keyPageDown')})`}>›</button>
        </div>
      )}
    </div>
  )
}

/** The three buttons, always in the same place at the bottom of the card (disabled while a document loads). */
function Actions({ wide, decide }: { wide: boolean; decide?: (how: How) => void }) {
  return (
    <div className="stack-actions">
      <button type="button" className="btn primary big act-file" disabled={!decide} onClick={() => decide?.('file')} title={`${t('fileWithSuggestions')} (→)`}><Icon name={ICON.check} big /><span>{wide ? t('fileWithSuggestions') : t('fileIt')}</span></button>
      <button type="button" className="btn big act-later" disabled={!decide} onClick={() => decide?.('later')} title={`${t('later')} (←)`}><Icon name={ICON.later} big /><span>{t('later')}</span></button>
      <button type="button" className="btn big act-trash" aria-label={t('trash')} disabled={!decide} onClick={() => decide?.('trash')} title={`${t('trash')} (${t('keyDelete')})`}><Icon name={ICON.trash} big /><span>{t('trash')}</span></button>
    </div>
  )
}

/** A card while its document loads (only when it was not fetched ahead): the same frame, the buttons in their place. */
function StackSkeleton({ layout }: { layout: string }) {
  const wide = layout === 'wide'
  return (
    <div className={`stack-card ${layout} skeleton`} aria-busy="true">
      <div className="preview" />
      <div className="stack-body">
        <div className="stack-main">
          <div className="stack-head"><h2 className="muted" role="status">{t('loading')}</h2></div>
          {!wide && <><div className="stack-sum" /><div className="stack-tags"><span className="chip add">+ {t('tagShort')}</span></div></>}
        </div>
        <Actions wide={wide} />
      </div>
    </div>
  )
}

/** The width of an element, followed with a ResizeObserver (0 until known). */
function useWidth() {
  const [w, setW] = useState(0)
  const ref = useCallback((el: HTMLElement | null) => {
    if (!el) return
    const ro = new ResizeObserver(([e]) => { const x = Math.floor(e.contentRect.width); setW(v => (v === x ? v : x)) })
    ro.observe(el)
    return () => ro.disconnect()
  }, [])
  return [ref, w] as const
}

/** How many of the children of a hidden measuring box fit: their real widths, the room of the visible row. */
function useFit(measure: React.RefObject<HTMLElement | null>, room: number, key: string, fit: (widths: number[], gap: number) => number) {
  const [n, setN] = useState(Number.MAX_SAFE_INTEGER)
  useLayoutEffect(() => {
    const el = measure.current
    if (!el || !room) return
    const widths = [...el.children].map(c => (c as HTMLElement).getBoundingClientRect().width)
    const gap = parseFloat(getComputedStyle(el).columnGap) || 0
    // measuring needs the rendered copies, so it runs after the layout, before the paint
    // eslint-disable-next-line react/set-state-in-effect
    setN(fit(widths, gap))
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key, room])
  return n
}

// The values of the compact card's line: who, when, how much and what first.
const SUMMARY = ['correspondent', 'doc_date', 'amount', 'doc_type', 'due_date', 'invoice_number', 'iban']

/** The compact card's line of values: as many as the line holds (at least one, cut with an ellipsis); a tap opens all. */
function ValuesLine({ d, onOpen }: { d: DocDetail; onOpen: () => void }) {
  const { sug, facts, current, hasOwn, currency } = factsOf(d)
  // the suggested values, and values set without a suggestion (e.g. a correspondent chosen in the sheet)
  const values = SUMMARY.filter(k => facts.some(([f]) => f === k) || (k in ALWAYS && hasOwn(k))).map(k => {
    const sg = sug[k] as Suggestion | undefined
    const label = t(FACTS.find(([f]) => f === k)![1])
    return { k, label, value: factValue(k, hasOwn(k) ? current(k) : sg?.value, currency), sure: hasOwn(k) || sg?.check === 'found' }
  })
  const [box, room] = useWidth()
  const measure = useRef<HTMLSpanElement>(null)
  const n = useFit(measure, room, values.map(v => v.k + v.value).join('|'), widths => Math.max(1, chipsFit(widths, room, 1, 0)))
  const one = (v: (typeof values)[number]) => <span key={v.k} className={v.sure ? 'sure' : 'tocheck'}>{v.sure ? '' : '? '}{v.value}</span>
  return (
    <button type="button" className="stack-sum" onClick={onOpen} aria-label={`${t('stackDetails')}: ${values.map(v => `${v.label} ${v.value}`).join(', ')}`}>
      <span className="vals" ref={box}>{values.length ? values.slice(0, n).map(one) : <span className="muted">{t('stackNoValues')}</span>}</span>
      <span className="vals vals-measure" ref={measure} aria-hidden="true">{values.map(one)}</span>
      <span className="sum-edit">✎ {t('stackDetails')}</span>
    </button>
  )
}

/** The compact card's chips: the document's tags (× removes, with Undo) and the suggested ones (a tap takes one, with
 * Undo), as many as `rows` rows of the real width hold; the rest behind "+N"; "+ Tag" opens the sheet to type. */
function ChipRow({ d, tagSugs, rows, edit, onSheet }: { d: DocDetail; tagSugs: TagSug[]; rows: number; edit: Edit; onSheet: () => void }) {
  const [box, room] = useWidth()
  const measure = useRef<HTMLDivElement>(null)
  const items = [
    ...d.tags.map(x => ({ key: `t:${x.id}`, el: (live: boolean) => <TagChip key={`t:${x.id}`} tag={x} onRemove={live ? () => removeTag(x, edit.removeTag, edit.addTag) : () => undefined} /> })),
    ...tagSugs.map(sg => ({ key: `s:${sg.name}`, el: (live: boolean) => <SuggestChip key={`s:${sg.name}`} s={sg} onTake={live ? () => {
      edit.addTag(sg.name, sg.group)
      toast(t('tagAddedToast', sg.name), () => edit.removeTag(sg.name))
    } : () => undefined} /> })),
  ]
  const n = useFit(measure, room, `${rows}|${items.map(x => x.key).join()}`, (widths, gap) => {
    const k = items.length  // the measuring box ends with a "+N" and a "+ Tag" chip
    return chipsFit(widths.slice(0, k), room, rows, gap, [widths[k + 1]], widths[k])
  })
  // a first tag too long for the row next to "+N" and "+ Tag" is still shown, cut with an ellipsis: never only "+N"
  const shown = Math.min(Math.max(n, room > 0 && d.tags.length > 0 ? 1 : 0), items.length), more = items.length - shown
  const add = <button type="button" className="chip add" onClick={onSheet}>+ {t('tagShort')}</button>
  return (
    <div className="stack-chips">
      <div className={`stack-tags${rows > 1 ? ' rows-2' : ''}`} ref={box}>
        {items.slice(0, shown).map(x => x.el(true))}
        {more > 0 && <button type="button" className="chip more" onClick={onSheet} aria-label={t('stackMoreTags', more)}>+{more}</button>}
        {add}
      </div>
      <div className="chip-measure" ref={measure} aria-hidden="true" inert>
        {items.map(x => x.el(false))}
        <span className="chip more">+{Math.max(items.length, 9)}</span>
        <span className="chip add">+ {t('tagShort')}</span>
      </div>
    </div>
  )
}

const StackCard = memo(function StackCard({ doc, pool, layout, w, full, onFull, split, onSplit, roomForHint, tagRows, onDecide, onChange, onGone, onBack }: {
  doc: DocDetail; pool: Tag[]; layout: 'wide' | 'narrow' | 'narrow land'; w: number; roomForHint: boolean; tagRows: number
  full: boolean; onFull: (on: boolean) => void
  split: number | null; onSplit: (v: number | null) => void
  onDecide: (how: How, d: DocDetail) => void; onChange: (d: DocDetail) => void; onGone: (id: string) => void; onBack: (id: string) => void
}) {
  const wide = layout === 'wide'
  const [d, setD] = useState(doc)
  const [big, setBig] = useState(false)
  const [ratio, setRatio] = useState(210 / 297)  // the page's width to height, from its picture (A4 until it is there)
  const [sheet, setSheet] = useState<'' | 'details' | 'tags' | 'dup' | 'inc'>('')
  const [pagesOpen, setPagesOpen] = useState(false)
  const [hintDone, setHintDone] = useStored('docs.stackHintDone')
  const card = useRef<HTMLElement>(null)
  const me = useMe()
  useEffect(() => setD(doc), [doc])
  const { tagSugs } = factsOf(d)
  const set = (x: DocDetail) => { setD(x); onChange(x) }
  const step = async <R,>(fn: () => Promise<R>) => { try { return await fn() } catch (e) { toastError(e); return undefined } }
  const edit: Edit = {
    apply: keys => { step(async () => set(await api.apply(d.id, keys))) },
    save: (k, v) => {
      const val = v.trim()
      const body: Record<string, unknown> = {}
      if (IN_FIELDS.includes(k)) body.fields = { ...(d.fields ?? {}), [k]: val }
      else if (k === 'amount') {
        // "120 CHF" sets the currency too; without one a document that has none takes the suggested one
        const [num, cur] = splitCurrency(val)
        const n = parseAmount(num)
        if (n === null) body.clear = ['amount']
        else if (Number.isNaN(n)) { toastError(t('amountInvalid', val)); return }
        else {
          body.amount = n
          const sugCur = (d.suggestions?.currency as Suggestion | undefined)?.value
          if (cur && cur !== d.currency) body.currency = cur
          else if (!cur && !d.currency && sugCur) body.currency = String(sugCur)
        }
      }
      else if (DATE_KEYS.includes(k)) { if (val) body[k] = val; else body.clear = [k] }
      else body[k] = val
      if (k === 'correspondent' || k === 'doc_type') namesCache = null  // a new name typed in is in the list next time
      step(async () => set(await api.update(d.id, body)))
    },
    addTag: (n, g) => { step(async () => set(await api.tag(d.id, [n], [], g))) },
    removeTag: n => { step(async () => set(await api.tag(d.id, [], [n]))) },
    set: x => set(x),
    pages: () => { setSheet(''); setPagesOpen(true) },
    trash: () => { setSheet(''); onDecide('trash', d) },
    gone: id => { setSheet(''); onGone(id) },
    back: id => onBack(id),
    // another space: the server renews the suggestions for it; Undo moves it back
    move: to => {
      const from = d.space_id
      if (!from || to === from) return
      step(async () => {
        set(await api.move(d.id, to)); changed('counts')
        const name = writableSpaces(me?.spaces).find(s => s.id === to)?.name ?? ''
        toast(t('stackMovedToast', name), () => { step(async () => { set(await api.move(d.id, from)); changed('counts') }) })
      })
    },
    // an object of the space: its tag (instead of another object's); Undo puts the tags back
    object: (to, from) => {
      const add = to?.tag ? [to.tag] : [], remove = from?.tag && from.tag !== to?.tag ? [from.tag] : []
      if (!add.length && !remove.length) return
      step(async () => {
        set(await api.tag(d.id, add, remove))
        toast(to ? t('stackObjectToast', to.name) : t('stackObjectOffToast', from!.name), () => { step(async () => set(await api.tag(d.id, remove, add))) })
      })
    },
  }
  const decide = (how: How) => { if (!hintDone) setHintDone(true); onDecide(how, d) }
  useEffect(() => {
    const on = (e: KeyboardEvent) => {
      if (!shortcutAllowed(e, card.current)) return
      const n = Number(e.key)
      const f: (() => void) | undefined = e.key === 'ArrowRight' || e.key === 'Enter' ? () => decide('file')
        : e.key === 'ArrowLeft' ? () => decide('later')
          : e.key === 'Delete' ? () => decide('trash')
            : e.key === 'z' ? () => { undoLast() }
              : n >= 1 && n <= 9 && tagSugs[n - 1] ? () => edit.addTag(tagSugs[n - 1].name, tagSugs[n - 1].group) : undefined
      if (f) { e.preventDefault(); f() }
    }
    window.addEventListener('keydown', on)
    return () => window.removeEventListener('keydown', on)
  })
  return <>
    <article ref={card} className={`stack-card ${layout}${wide && split ? ' split' : ''}`} style={wide && split ? { '--split': `${split * 100}%` } as React.CSSProperties : undefined} tabIndex={0} aria-label={t('stackCard', d.title)} aria-describedby={wide ? 'keys-hint' : undefined}>
      {/* wide: the column as wide as the page at full height, no empty space beside it (owner 2026-12-16: „warum soviel
          whitespace um das PDF?“ – „ok“); the fields get the rest */}
      {/* a pure XML e-invoice has no page: its readable table instead of a blurred preview (owner: „irgendwie rendert das
          nicht scharf“) */}
      {einvoiceOf(d) && !pictureOf(d, w)
        ? <div className="preview stack-einvoice" style={{ '--ratio': ratio } as React.CSSProperties}><EInvoiceTable key={d.id} id={d.id} /></div>
        : isLocked(d) ? <div className="preview" style={{ '--ratio': ratio } as React.CSSProperties}><div className="stack-locked"><span className="big" aria-hidden="true">🔒</span><span>{t('pdfLocked')}</span><Link className="btn" to={`/documents/${d.id}`}>{t('pdfUnlock')}</Link></div></div>
        : <div className="preview" style={{ '--ratio': ratio } as React.CSSProperties}><Page key={d.id} d={d} w={w} onOpen={() => setBig(true)} onRatio={setRatio} full={!wide && full} onFull={wide ? undefined : onFull} /></div>}
      {wide && <Splitter card={card} split={split} onSplit={onSplit} />}
      <div className="stack-body">
        <div className="stack-main">
        <div className="stack-head">
          {wide && <div className="small muted">{tMaybe(`via_${d.source}`) ?? d.source} · {fmtDate(d.created_at)} · {d.text_source ? `${t('textSource')}: ${tMaybe(`ts_${d.text_source}`) ?? d.text_source}` : t('noText')}</div>}
          <h2 title={d.title}><Link to={`/documents/${d.id}`} className="plain">{d.title}</Link></h2>
        </div>
        {wide ? <Details d={d} pool={pool} edit={edit} onFields={() => setSheet('details')} /> : <>
          <ValuesLine d={d} onOpen={() => setSheet('details')} />
          <ChipRow d={d} tagSugs={tagSugs} rows={tagRows} edit={edit} onSheet={() => setSheet('tags')} />
          {/* one line for what needs a look: an incomplete scan first, then a possible duplicate, else a proposed rotation */}
          {(d.incomplete?.length ?? 0) > 0
            ? <button type="button" className="stack-note" onClick={() => setSheet('inc')}><span className="grow ellipsis">◫ {t(d.incomplete![0].role === 'incomplete' ? 'incShort' : 'incShortOther')} {d.incomplete![0].title}</span><span className="sum-edit">{t('dupCheck')}</span></button>
            : (d.duplicates?.length ?? 0) > 0
            ? <button type="button" className="stack-note" onClick={() => setSheet('dup')}><span className="grow ellipsis">⧉ {t('dupLooksLike')} {d.duplicates![0].title}</span><span className="sum-edit">{t('dupCheck')}</span></button>
            : <RotateHint d={d} set={set} compact />}
        </>}
        </div>
        {!hintDone && roomForHint && (
          <div className="stack-hint small" role="note">
            <span className="grow">{wide ? t('stackHintWide') : t('stackHint')}</span>
            <button type="button" className="x" aria-label={t('close')} title={t('close')} onClick={() => setHintDone(true)}>×</button>
          </div>
        )}
        <Actions wide={wide} decide={decide} />
        {wide && <div className="small muted keys-hint" id="keys-hint">{t('keysHint')}</div>}
      </div>
    </article>
    {/* outside the card: its touch-action must not reach the sheet */}
    {sheet && !(sheet === 'inc' && !d.incomplete?.length) && (  /* the last incomplete-scan hint dismissed: the sheet closes */
        <Dialog label={sheet === 'tags' ? t('tags') : sheet === 'dup' ? t('dupLooksLike') : sheet === 'inc' ? t('incFilter') : t('stackDetails')} onClose={() => setSheet('')} className="sheet-dlg">
          <div className="sheet stack-sheet">
            <div className="row sheet-head">
              <h2 className="grow ellipsis">{d.title}</h2>
              <button type="button" className="btn" data-autofocus={sheet !== 'tags' || undefined} onClick={() => setSheet('')}>{t('close')}</button>
            </div>
            {sheet === 'inc' ? <IncompleteList d={d} set={set} onGone={edit.gone} onBack={edit.back} /> : sheet === 'dup' ? <DupList d={d} set={set} onTrash={edit.trash} /> : <Details d={d} pool={pool} edit={edit} focusTags={sheet === 'tags'} />}
            {sheet === 'details' && <CustomFields doc={d} readOnly={false} onSaved={set} plain />}
          </div>
        </Dialog>
      )}
    {big && <Viewer doc={d} onClose={() => setBig(false)} />}
    {pagesOpen && <PagesDialog doc={d} onClose={() => setPagesOpen(false)} onChange={set} openNew={false} />}
  </>
})

/** The stack's area: its size decides the card's layout and the picture width the server renders. */
function useArea() {
  const [area, setArea] = useState({ w: 0, h: 0 })
  const ref = useCallback((el: HTMLDivElement | null) => {
    if (!el) return
    const ro = new ResizeObserver(([e]) => {
      const w = Math.round(e.contentRect.width), h = Math.round(e.contentRect.height)
      setArea(a => (a.w === w && a.h === h ? a : { w, h }))
    })
    ro.observe(el)
    return () => ro.disconnect()
  }, [])
  return [ref, area] as const
}

export function StackPage() {
  usePageTitle(t('stack'))
  useState(() => { objectsCache = null })  // objects made since the last visit (before the first card asks for them)
  // A fixed screen: the page itself never scrolls or bounces while the stack is open (styles: html.fixed-screen).
  useEffect(() => {
    document.documentElement.classList.add('fixed-screen')
    return () => document.documentElement.classList.remove('fixed-screen')
  }, [])
  const list = useLoad(async () => (await api.list({ status: 'inbox', limit: 500 })).items.map(x => x.id).reverse(), [], ['docs'])
  const [pool, setPool] = useState<Tag[]>([])
  const loadPool = useCallback(() => { api.tags().then(r => setPool(r.items)).catch(() => undefined) }, [])
  useEffect(loadPool, [loadPool])
  useChanged(loadPool, ['tags'])
  const [gone, setGone] = useState<string[]>([])
  const [skipped, setSkipped] = useState<string[]>([])
  const [front, setFront] = useState<string | null>(null)
  const [seen, setSeen] = useState<string[]>([])
  const [, redraw] = useReducer((x: number) => x + 1, 0)
  const [failed, setFailed] = useState<{ id: string; error: unknown } | null>(null)
  const [wrapRef, area] = useArea()
  const wide = area.w >= WIDE
  const layout = wide ? 'wide' : area.w > area.h * 1.3 ? 'narrow land' : 'narrow'
  // the chips of a compact card: one row on a phone (the screen never scrolls), two on a wider window when there is height
  const tagRows = !wide && window.innerWidth > 699 && area.h >= 520 ? 2 : 1
  const [split, setSplit] = useSplit()
  const [full, setFull] = useFull()
  const w = previewWidth(wide ? area.w * (split ?? 0.58) - 20 : area.w - 20, wide ? area.h - 36 : full ? 0 : area.h * 0.6, window.devicePixelRatio || 1)
  const [at, setAt] = useState<string | null>(null)  // swiped to: the stack goes on from there
  const base = stackOrder(list.data ?? [], gone, skipped, front), order = stackFrom(base, at)
  const current = order[0]
  useEffect(() => { listeners.add(redraw); return () => { listeners.delete(redraw) } }, [])
  // The current document and the next four: fetched ahead, so clicking through quickly never waits, pictures included (once the card's size is known).
  // and the one a swipe to the right shows
  const near = [...new Set([...order.slice(0, 5), ...order.slice(-1)])], ahead = near.join()
  useEffect(() => {
    if (!area.w) return
    near.forEach((id, i) => fetchDoc(id, w).catch(e => { if (i === 0) setFailed({ id, error: e }) }))
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [ahead, w, area.w])
  const doc = current ? docs.get(current) : undefined
  // "2 of 5": the place in this round through the stack; documents put back for later start a new round.
  const round = current && seen.includes(current) ? [] : seen
  const rest = base.filter(x => !round.includes(x)), position = round.length + Math.max(0, current ? rest.indexOf(current) : 0) + 1, total = round.length + rest.length
  const back = useCallback((id: string) => {
    forget(id)
    setSkipped(s => s.filter(x => x !== id)); setGone(g => g.filter(x => x !== id)); setSeen(s => s.filter(x => x !== id)); setFront(id); setAt(id)
  }, [])
  // A decision shows the next document at once; the server call runs behind it.
  const lastDecision = useRef(-1e9), orderRef = useRef(order)
  useEffect(() => { orderRef.current = order })
  // On the phone a sideways swipe leafs through the stack and decides nothing (owner, 2026-12-30): to the left the next
  // document, to the right the one before – from the first one that is the last one scanned. Nothing moves along.
  useEffect(() => {
    const el = document.querySelector<HTMLElement>('.stack-wrap')
    if (wide || !el) return
    let start: { x: number; y: number; at: number } | null = null
    const down = (e: TouchEvent) => { const p = e.touches[0]; start = e.touches.length === 1 && swipeStartOk(e.target, p.clientX) ? { x: p.clientX, y: p.clientY, at: Date.now() } : null }
    const up = (e: TouchEvent) => {
      const s = start, p = e.changedTouches[0], all = orderRef.current
      start = null
      if (!s || !p || all.length < 2 || !isSwipe(p.clientX - s.x, p.clientY - s.y, Date.now() - s.at)) return
      setAt(p.clientX < s.x ? all[1] : all[all.length - 1])
    }
    const off = () => { start = null }
    el.addEventListener('touchstart', down, { passive: true }); el.addEventListener('touchend', up); el.addEventListener('touchcancel', off)
    return () => { el.removeEventListener('touchstart', down); el.removeEventListener('touchend', up); el.removeEventListener('touchcancel', off) }
  }, [wide, !current]) // eslint-disable-line react-hooks/exhaustive-deps
  const decide = useCallback((how: How, d: DocDetail) => {
    // A double tap decides once: a second decision within 250 ms (the next card is already there) is ignored;
    // quicker than that nobody clicks through a stack on purpose.
    const now = performance.now()
    if (now - lastDecision.current < 250) return
    lastDecision.current = now
    const id = d.id
    setFront(f => (f === id ? null : f))
    setAt(orderRef.current.find((x, i) => i > 0 && x !== id) ?? null)  // on to the next one from here
    setSeen(s => [...(s.includes(id) ? [] : s), id])
    if (how === 'later') { setSkipped(s => [...s.filter(x => x !== id), id]); quietUndo(() => back(id)); return }  // nothing happened to the document: no message (owner, 2026-12-30)
    setGone(g => [...g, id])
    forget(id)
    const { sug, hasOwn } = factsOf(d)
    // Only sure suggestions, and only where nothing is filled in yet; "please check" stays for the person.
    const keys = how === 'file' ? FACTS.map(([k]) => k).filter(k => { const s = sug[k] as Suggestion | undefined; return !!s && !Array.isArray(s) && !hasOwn(k) && s.check === 'found' }) : []
    // the currency goes with the amount it belongs to (when the document has none yet)
    if (keys.includes('amount') && !d.currency && (sug.currency as Suggestion | undefined)?.check === 'found') keys.push('currency')
    const fieldsBefore = d.fields ?? {}
    const work = how === 'file'
      ? (async () => { if (keys.length) await api.apply(id, keys); await api.file(id) })()
      : api.trash(id).then(() => undefined)
    const note = toast(t(how === 'file' ? 'filedToast' : 'trashToast', d.title), async () => {
      try {
        await work
        if (how === 'file') {
          await api.unfile(id)
          const top = keys.filter(k => !IN_FIELDS.includes(k))
          if (keys.length) await api.update(id, { ...(keys.some(k => IN_FIELDS.includes(k)) ? { fields: fieldsBefore } : {}), clear: top })
        } else await api.restore(id)
        back(id); changed('counts')
      } catch (e) { toastError(e) }
    }, undefined, wide ? undefined : 5000)  // on the phone it lies over the bottom bar: not for long
    work.then(() => changed('counts'), e => {
      // Nothing was decided: the document comes back on top and the message says why.
      dismiss(note); toastError(e); back(id)
    })
  }, [back, wide])
  const keep = useCallback((d: DocDetail) => { docs.set(d.id, d) }, [])
  // An incomplete scan accepted on its own card went to the trash: the next document shows; Undo brings it back on top.
  const toTrash = useCallback((id: string) => { forget(id); setSeen(s => [...(s.includes(id) ? [] : s), id]); setGone(g => [...g, id]) }, [])
  if (list.data === undefined) return list.error ? <ErrorBox error={list.error} onRetry={list.reload} /> : <p className="muted loading" role="status">{t('loading')}</p>
  return (
    <section className="stack-page">
      <div className="page-head">
        <h1>{t('stack')}</h1>
        {order.length > 0 && <span className="muted small" aria-live="polite">{t('stackOf', Math.min(position, total), total)}</span>}
      </div>
      {list.error ? <ErrorBox error={list.error} onRetry={list.reload} /> : null}
      {!current && (
        <div className="done-state">
          <div className="big">{t('allFiled')} ✓</div>
          <div>{t('allFiledHint')}</div>
          <div className="row">
            <label className="btn primary upload-here">{t('upload')}<input type="file" multiple className="sr-only" onChange={e => { void uploadFiles([...(e.target.files ?? [])]); e.target.value = '' }} /></label>
            <Link className="btn" to="/scan">{t('scan')}</Link><Link className="btn" to="/documents">{t('documents')}</Link></div>
        </div>
      )}
      {current && failed?.id === current && !doc ? <ErrorBox error={failed.error} onRetry={() => { forget(current); setFailed(null); fetchDoc(current, w).catch(e => setFailed({ id: current, error: e })) }} /> : null}
      {current && (
        <div className={`stack-wrap ${wide ? 'wide' : ''}`} ref={wrapRef}>
          {doc && area.w > 0
            ? <StackCard key={doc.id} doc={doc} pool={pool} layout={layout} w={w} full={full} onFull={setFull} split={split} onSplit={setSplit} roomForHint={wide || area.h >= 380} tagRows={tagRows} onDecide={decide} onChange={keep} onGone={toTrash} onBack={back} />
            : failed?.id !== current && <StackSkeleton layout={layout} />}
        </div>
      )}
    </section>
  )
}

// --- the line between page and fields: draggable (owner 2026-12-16: „das flexibel (hier viel whitespace rechts, kann
// der user selber bestimmen)“) --------------------------------------------------------------------------------------

const SPLIT_KEY = 'docs.stack-split'
const SPLIT_MIN = 0.2, SPLIT_MAX = 0.8
const clampSplit = (v: number) => Math.round(Math.min(SPLIT_MAX, Math.max(SPLIT_MIN, v)) * 1000) / 1000

/** The share of the card's width the page column takes, kept in this browser; null: as wide as the page at full height. */
function useSplit(): [number | null, (v: number | null) => void] {
  const [v, setV] = useState<number | null>(() => {
    try { const s = Number(localStorage.getItem(SPLIT_KEY)); return s > 0 ? clampSplit(s) : null } catch { return null }
  })
  const set = useCallback((x: number | null) => {
    setV(x)
    try { if (x == null) localStorage.removeItem(SPLIT_KEY); else localStorage.setItem(SPLIT_KEY, String(x)) } catch { /* private mode */ }
  }, [])
  return [v, set]
}

const FULL_KEY = 'docs.stackFull'
/** On the phone: the page at full width instead of whole, kept in this browser. */
function useFull(): [boolean, (on: boolean) => void] {
  const [on, setOn] = useState(() => { try { return localStorage.getItem(FULL_KEY) === '1' } catch { return false } })
  const set = useCallback((x: boolean) => {
    setOn(x)
    try { if (x) localStorage.setItem(FULL_KEY, '1'); else localStorage.removeItem(FULL_KEY) } catch { /* private mode */ }
  }, [])
  return [on, set]
}

/** Drag with the mouse (or pen), ← → by keyboard; a double click or Enter goes back to the automatic width. */
function Splitter({ card, split, onSplit }: { card: React.RefObject<HTMLElement | null>; split: number | null; onSplit: (v: number | null) => void }) {
  const now = () => {
    const c = card.current, p = c?.querySelector('.preview')
    return c && p ? p.getBoundingClientRect().width / c.getBoundingClientRect().width : 0.5
  }
  const at = (x: number) => { const r = card.current?.getBoundingClientRect(); return r ? clampSplit((x - r.left) / r.width) : null }
  return (
    <div className="stack-split" role="separator" aria-orientation="vertical" tabIndex={0} aria-label={t('stackSplit')} title={t('stackSplitHint')}
      aria-valuemin={SPLIT_MIN * 100} aria-valuemax={SPLIT_MAX * 100} aria-valuenow={Math.round((split ?? now()) * 100)} data-testid="stack-split"
      onPointerDown={e => {
        if (e.button !== 0) return
        e.preventDefault(); e.stopPropagation()
        const el = e.currentTarget
        el.setPointerCapture(e.pointerId)
        const move = (ev: PointerEvent) => { const v = at(ev.clientX); if (v != null) onSplit(v) }
        const up = () => { el.removeEventListener('pointermove', move); el.removeEventListener('pointerup', up); el.removeEventListener('pointercancel', up) }
        el.addEventListener('pointermove', move); el.addEventListener('pointerup', up); el.addEventListener('pointercancel', up)
      }}
      onDoubleClick={() => onSplit(null)}
      onKeyDown={e => {
        const step = e.key === 'ArrowLeft' ? -0.02 : e.key === 'ArrowRight' ? 0.02 : 0
        if (step) onSplit(clampSplit((split ?? now()) + step))
        else if (e.key === 'Enter' || e.key === 'Home') onSplit(null)
        else return
        e.preventDefault(); e.stopPropagation()  // not the card's keys (→ file, ← later)
      }} />
  )
}

