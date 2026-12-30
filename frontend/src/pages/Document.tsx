// One document: the pages, the values (form), paper original, tags, own fields, files, text, history. "Pages" turns
// pages for display and splits the document into new ones (the original stays); hints for a proposed rotation and for
// a possible duplicate stand at the top. An e-invoice shows its data (an XRechnung as a table in place of the pages, a
// ZUGFeRD/Factur-X PDF in a card with its warnings) and offers to take over the values not set yet.
import { useEffect, useRef, useState } from 'react'
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { api, asShownUrl, fileUrl, workingUrl, type DocDetail, type Recipient, type Suggestion, type Tag, type TagSug } from '../api'
import { BankFileTable } from '../components/BankFile'
import { EInvoiceCard, EInvoiceTable } from '../components/EInvoice'
import { ReceiptCard } from '../components/Receipt'
import { BatchUndoButton } from '../components/Batch'
import { CustomFields } from '../components/CustomFields'
import { DocLinks, DocReminders } from '../components/DocReminders'
import { DeadlineList } from '../components/Deadlines'
import { AskPanel } from '../components/AskPanel'
import { DocTodos } from '../components/Todos'
import { MailGroup } from '../components/MailGroup'
import { confirmDialog, Dialog, promptDialog } from '../components/Dialog'
import { ErrorBox } from '../components/Load'
import { Preview } from '../components/Preview'
import { MailView } from '../components/MailView'
import { TextHits } from '../components/Marked'
import { PdfPasswordNote, PdfUnlock } from '../components/PdfUnlock'
import { DupHint, IncompleteHint, PagesDialog, RotateHint } from '../components/Pages'
import { FormDialog } from '../components/Form'
import { BrowseBar } from '../components/Browse'
import { Icon, ICON } from '../components/Icon'
import { hasPages, turnedPages } from '../lib/pages'
import { useBrowserViewer, workingDiffers } from '../lib/working'
import { SuggestChip, TagEditor } from '../components/Tags'
import { WorkflowButtons } from '../components/WorkflowButtons'
import { Versions } from '../components/Versions'
import { SendMailDialog } from '../components/SendMail'
import { DocSpace } from '../components/SpacePicker'
import { readOnlyIn } from '../lib/space'
import { changed } from '../lib/events'
import { einvoiceOf, einvoicePending, fmtDate, isBankFile, isLocked, isMail, receiptOf, renderedFile, renderedLabel, typeName } from '../lib/docs'
import { editAmount, parseAmount } from '../lib/format'
import { useBusy, useLoad, useMedia, usePageTitle } from '../lib/hooks'
import { useMe } from '../lib/session'
import { afterUndo, toast, toastError } from '../lib/toast'
import { fmtBytes, t, tMaybe } from '../i18n'
import { PaymentBox } from './Payment'
import { differs, useUnsaved } from '../lib/unsaved'

const formOf = (doc: DocDetail): Record<string, string> => ({
  title: doc.title, correspondent: doc.correspondent ?? '', doc_type: doc.doc_type ?? '', doc_date: doc.doc_date ?? '', amount: editAmount(doc.amount),
  due_date: doc.due_date ?? '', asn: doc.asn?.toString() ?? '', note: doc.note ?? '', paper_location: doc.paper_location ?? '', destroy_after: doc.destroy_after ?? '',
})

export function DocumentPage() {
  const { id = '' } = useParams()
  const state = useLoad(() => api.get(id), [id])
  usePageTitle(state.data?.title ?? t('documents'))
  if (state.data === undefined || state.data.id !== id) {
    if (state.error) return <section><div className="page-head"><h1>{t('documents')}</h1></div><ErrorBox error={state.error} onRetry={state.reload} /><Link to="/documents">← {t('documents')}</Link></section>
    return <p className="muted loading" role="status">{t('loading')}</p>
  }
  return <DocumentView key={id} initial={state.data} />
}

function DocumentView({ initial }: { initial: DocDetail }) {
  const nav = useNavigate()
  const [params, setParams] = useSearchParams()
  const hl = params.get('q')?.trim() ?? ''  // opened from a search: its hits are marked in the text
  const [d, setD] = useState(initial)
  const [pool, setPool] = useState<Tag[]>([])
  const [types, setTypes] = useState<{ id: string; name: string; code?: string | null }[]>([])
  const [form, setForm] = useState<Record<string, string>>(() => formOf(initial))
  const [history, setHistory] = useState<{ id: number; at: string; actor: string; action: string; detail?: { batch?: string; undo?: boolean } }[]>([])
  const [busy, run] = useBusy()
  const [pagesOpen, setPagesOpen] = useState(false)
  const [formOpen, setFormOpen] = useState(false)
  const [mail, setMail] = useState(false)
  const swipeArea = useRef<HTMLElement>(null)
  const phone = useMedia('(max-width: 760px)')
  const browserViewer = useBrowserViewer(d)  // the working version in the browser's PDF viewer (desktop, chosen in the settings)
  const [acts, setActs] = useState(false)
  const [asking, setAsking] = useState(false)
  const me = useMe()
  const appOwned = !!d.owner_app && d.owner_app !== 'docs'  // ERP link: another app owns it; read only here, changed in the app
  const readOnly = appOwned || readOnlyIn(me?.spaces, d.space_id)  // read access only: no form, no write actions (third review M4)
  useEffect(() => {
    api.tags().then(r => setPool(r.items)).catch(() => undefined)
    api.docTypes().then(r => setTypes(r.items)).catch(() => undefined)
    api.audit(initial.id).then(r => setHistory(r.items)).catch(() => undefined)
  }, [initial.id])
  const amountBad = Number.isNaN(parseAmount(form.amount ?? ''))
  useUnsaved(differs(form, formOf(d)))
  const set = (x: DocDetail, refill = false) => { setD(x); if (refill) setForm(formOf(x)) }
  // While the working version is made in the background, ask now and then: the viewer and the downloads take it when ready.
  const workingPending = d.working?.state === 'pending'
  useEffect(() => {
    if (!workingPending) return
    const timer = window.setInterval(() => {
      if (document.hidden) return
      api.working(d.id).then(w => { if (w.state !== 'pending') setD(x => x.id === d.id ? { ...x, working: w } : x) }, () => {})
    }, 15000)
    return () => window.clearInterval(timer)
  }, [d.id, workingPending])
  const save = async () => {
    // Retention is only extended by saving; an earlier destroy date or none is a correction with a reason (kept in the
    // history), asked first – cancelling it saves nothing.
    const was = d.destroy_after ?? '', now = form.destroy_after ?? ''
    const shorter = !!was && (!now || now < was)
    const reason = shorter ? await promptDialog(t('paperRetentionReason')) : null
    if (shorter && !reason) return
    await run(async () => {
      const body: Record<string, unknown> = { title: form.title, correspondent: form.correspondent, doc_type: form.doc_type, note: form.note }
      const clear: string[] = []
      for (const k of ['doc_date', 'due_date', 'paper_location']) { if (form[k]) body[k] = form[k]; else clear.push(k) }
      if (now && now !== was && !shorter) body.destroy_after = now
      const amount = parseAmount(form.amount ?? '')
      if (amount === null) clear.push('amount'); else body.amount = amount
      if (form.asn) body.asn = Number(form.asn); else clear.push('asn')
      body.clear = clear
      let saved = await api.update(d.id, body)
      if (shorter && reason) saved = await api.retention(d.id, now || null, reason)
      set(saved, true); changed('docs')
    }, t('saved'))
  }
  const field = (k: string, label: string, type = 'text', extra: Record<string, unknown> = {}) => (
    <label className="f">{label}<input className="field" type={type} value={form[k] ?? ''} onChange={e => setForm({ ...form, [k]: e.target.value })} {...extra} /></label>
  )
  const tagOp = (fn: () => Promise<DocDetail>) => { fn().then(x => set(x)).catch(toastError) }
  // After "to the trash": back where one came from inside the app, else to the document list (never out of the app).
  const leave = () => { if (((window.history.state as { idx?: number } | null)?.idx ?? 0) > 0) nav(-1); else nav('/documents', { replace: true }) }
  const tagSugs = ((d.suggestions?.tags as TagSug[] | undefined) ?? []).filter(s => !d.tags.some(x => x.name.toLowerCase() === s.name.toLowerCase()))
  const main = d.files.find(f => f.role === 'main')
  // A web page or an Office file: the PDF the renderer made of it is shown; the original stays the document's file
  const rendered = renderedFile(d)
  // Came from the shared inbox and was put here (sure, by a marker or by hand): "wrong recipient" sends it back there.
  const rec = d.suggestions?._recipient as unknown as (Recipient & { assigned?: string }) | undefined
  const routedHere = !!rec && !d.deleted_at && (d.space_id === rec.assigned || (rec.sure && d.space_id === rec.space_id))
  const toTrash = () => run(async () => {
    await api.trash(d.id); changed('docs', 'counts')
    toast(t('trashToast', d.title), () => { api.restore(d.id).then(() => changed('docs', 'counts')).catch(toastError) })
    leave()
  })
  // Merged or arranged with the originals taken: it can be separated into those documents again, at any time (not only
  // while the toast's Undo shows; Fable review 2026-12-15)
  const separable = !d.deleted_at && !readOnly && d.files.some(f => f.role === 'original' && f.original_of)
    && d.files.some(f => f.role === 'main' && f.derived?.how === 'merge')
  const separate = async () => {
    if (!(await confirmDialog(t('sepAgainQ'), { text: t('sepAgainHint'), ok: t('sepAgain') }))) return
    run(async () => {
      const out = await api.merge({ undo: d.id }); changed('docs', 'counts')
      toast(t('pbUndone'))
      if (out.restored?.length) nav(`/documents/${out.restored[0]}`); else leave()
    })
  }
  // the ASN of a label's QR code or of the page text that was not taken (another document has it, this one has another, or it
  // does not look like a label of the range): to check
  const qrAsn = d.suggestions?.asn as (Suggestion & { label?: string }) | undefined
  const qrAsnShown = qrAsn && (qrAsn.label ? qrAsn.label !== d.asn_label : Number(qrAsn.value) !== d.asn) ? (qrAsn.label ?? `ASN ${Number(qrAsn.value)}`) : null
  // An e-invoice: its values not taken over yet (never over a value that is set) and a version that reloads its view
  const inv = einvoiceOf(d)
  const invPending = inv && !readOnly && !d.deleted_at ? einvoicePending(d as unknown as Parameters<typeof einvoicePending>[0]) : []
  const invVersion = JSON.stringify(inv ?? '').length + String(d.files.find(f => f.role === 'main')?.version ?? '')
  const invTake = invPending.length > 0 && (
    <div className="row small hint-row compact" role="note">
      <span className="grow">🧾 {t('eiPending', invPending.length)}</span>
      <button type="button" className="btn sm" disabled={busy} title={t('eiTakeHint')}
        onClick={() => run(async () => { set(await api.apply(d.id, invPending), true); changed('docs') }, t('saved'))}>{t('eiTake')}</button>
    </div>
  )
  // A receipt with the TSE code (KassenSichV): its data, and its values not taken over yet (never over a value that is set)
  const receipt = receiptOf(d)
  const recPending = receipt && !readOnly && !d.deleted_at ? einvoicePending(d as unknown as Parameters<typeof einvoicePending>[0], 'receipt_qr') : []
  const recTake = recPending.length > 0 && (
    <div className="row small hint-row compact" role="note">
      <span className="grow">{t('rcPending', recPending.length)}</span>
      <button type="button" className="btn sm" disabled={busy} title={t('rcTakeHint')}
        onClick={() => run(async () => { set(await api.apply(d.id, recPending), true); changed('docs') }, t('saved'))}>{t('eiTake')}</button>
    </div>
  )
  // The actions; on a phone behind a floating, see-through button, so the page shows the document (owner 2026-12-16:
  // „ganz schön viele knöppe: lieber hinter ein menü? schwebender halbtransparenter button, dass viel dokument sichtbar ist“)
  const actions = (
    <>
          {!readOnly && d.status === 'inbox' ? <button className="btn primary" disabled={busy} onClick={() => run(async () => { set(await api.file(d.id)); changed('docs', 'counts') })}><Icon name={ICON.file} />{t('fileIt')}</button> : null}
          {!readOnly && <WorkflowButtons id={d.id} version={d.tags.map(x => x.name).join()} onDone={x => { set(x); changed('docs', 'counts') }} />}
          {!d.deleted_at && <button className="btn" onClick={() => setMail(true)} title={t('smHint')}><Icon name={ICON.mail} />{t('smButton')}</button>}
          {!d.deleted_at && me?.ask_ready && <button className="btn" onClick={() => setAsking(true)} title={t('askButtonHint')} data-testid="ask-doc">✦ {t('askButton')}</button>}
          <DocSpace spaceId={d.space_id} readOnly={readOnly} onMove={sid => run(async () => { set(await api.move(d.id, sid)); changed('docs', 'counts') }, t('saved'))} />
          {!readOnly && <>
          {/* the working version is what is downloaded; the original beside it, bit for bit (owner 2026-12-16) */}
          {main && (workingDiffers(d) ? <>
            <a className="btn" href={workingUrl(d.id, true)} title={t('dlWorkingHint')} data-testid="download-working"><Icon name={ICON.download} />{t('download')}</a>
            <a className="btn ghost" href={fileUrl(main.id, true)} title={t('dlOriginalHint')}>{t('dlOriginal')}</a>
          </> : !d.working && turnedPages(d) && !isLocked(d) ? <>
            <a className="btn" href={asShownUrl(d.id)} title={t('dlAsShownHint')} data-testid="download-as-shown"><Icon name={ICON.download} />{t('dlAsShown')}</a>
            <a className="btn ghost" href={fileUrl(main.id, true)} title={t('dlOriginalHint')}>{t('dlOriginal')}</a>
          </> : <a className="btn" href={fileUrl(main.id, true)}><Icon name={ICON.download} />{t('download')}</a>)}
          {!d.deleted_at && !readOnly && <Link className="btn" to={`/documents/${d.id}/reply`} title={t('rpReplyHint')}><Icon name={ICON.reply} />{t('rpReply')}</Link>}
          <button className="btn" disabled={busy} onClick={() => run(async () => set(await api.reread(d.id), true), t('saved'))}><Icon name={ICON.reread} />{t('reread')}</button>
          {hasPages(d) && !d.deleted_at && !readOnly && !isLocked(d) && <button className="btn" onClick={() => setPagesOpen(true)} title={t('pgPagesHint')}><Icon name={ICON.pages} />{t('pgPages')}</button>}
          {(d.form_fields ?? 0) > 0 && !d.deleted_at && !readOnly && !isLocked(d) && <button className="btn" onClick={() => setFormOpen(true)} title={t('ffHint')} data-testid="fill-form"><Icon name={ICON.form} />{t('ffOpen')}</button>}
          {separable && <button className="btn" disabled={busy} onClick={separate} title={t('sepAgainHint')} data-testid="separate-again"><Icon name={ICON.split} />{t('sepAgain')}</button>}
          {routedHere && <button className="btn" title={t('grpWrongRecipientHint')} onClick={() => { afterUndo(t('grpReturnedToast', d.title), `ret:${d.id}`, async () => { await api.sendBack(d.id); changed('docs', 'counts') }); leave() }}><Icon name={ICON.shared} />{t('grpWrongRecipient')}</button>}
          {d.deleted_at
            ? <button className="btn" disabled={busy} onClick={() => run(async () => { set(await api.restore(d.id)); changed('docs', 'counts') })}><Icon name={ICON.restore} />{t('restore')}</button>
            : <button className="btn danger" disabled={busy} onClick={toTrash} aria-label={t('toTrash')} title={t('toTrash')}><Icon name={ICON.trash} /><span>{t('toTrash')}</span></button>}
          </>}
    </>
  )
  // the status as a symbol right of the title, in muted colours (owner 2026-12-16: „stapel / ordner / mülleimer?“ –
  // „würde ich rechts neben den titel machen, mit gedeckten farben“)
  const status = d.deleted_at ? 'trash' : d.status === 'inbox' ? 'stack' : 'folder'
  const statusName = d.deleted_at ? t('trash') : d.status === 'inbox' ? t('inbox') : t('filed')
  const statusIcon = <span className={`doc-status ${status}`} role="img" aria-label={statusName} title={statusName} data-testid="doc-status"><Icon name={ICON[status]} /></span>
  // a click on an action closes the sheet (the choice of space stays open: it is a list)
  const closeOnAction = (e: React.MouseEvent) => { if ((e.target as HTMLElement).closest('button, a')) setActs(false) }
  return (
    <section ref={swipeArea}>
      <BrowseBar id={d.id} swipeArea={swipeArea} />
      <div className="page-head doc-head">
        <h1>{d.title}{statusIcon}</h1>
        {appOwned && <span className="chip" title={t('docAppOwnedHint')}>{t('docAppOwned', d.owner_app!.toUpperCase(), d.external_ref ? `${d.external_ref.kind} ${d.external_ref.id}` : '–')}</span>}
        {!phone && <div className="row doc-acts">{actions}</div>}
      </div>
      <div className="doc">
        {inv && !inv.embedded
          ? <div className="col" style={{ minWidth: 0 }}><EInvoiceTable id={d.id} version={invVersion} /></div>
          : isBankFile(d)
          ? <div className="col" style={{ minWidth: 0 }}><BankFileTable id={d.id} version={String(d.fields.bank_format) + (d.fields.entries ?? '')} /></div>
          : isMail(d)
            ? <div className="col" style={{ minWidth: 0 }}><MailView id={d.id} version={String(d.fields.mail_subject ?? '') + (d.text?.length ?? 0)} /></div>
            : isLocked(d)
              ? <div className="col" style={{ minWidth: 0 }}><PdfUnlock id={d.id} readOnly={readOnly} appOwned={appOwned} onDone={x => { set(x, true); changed('docs') }} /></div>
              : <div className={`viewer preview${browserViewer ? ' pdf' : ''}`} style={{ width: 'auto' }}><Preview doc={d} all /></div>}
        <div className="col">
          {rendered && main && (
            <div className="row small hint-row compact" role="note" data-testid="rendered-hint">
              <span className="grow" title={t('renderedHint')}>📄 {renderedLabel(rendered)}</span>
              <a className="btn sm" href={fileUrl(main.id, true)} title={main.filename}>{t('renderedOriginal')}</a>
              <a className="btn sm" href={fileUrl(rendered.id, true)} title={rendered.filename}>{t('renderedPdf')}</a>
            </div>
          )}
          {!readOnly && <RotateHint d={d} set={x => set(x)} />}
          {!readOnly && <IncompleteHint d={d} set={x => set(x)} />}
          {!readOnly && <DupHint d={d} set={x => set(x)} onTrash={toTrash} />}
          {inv?.embedded ? <EInvoiceCard id={d.id} version={invVersion}>{invTake}</EInvoiceCard> : invTake}
          {receipt && <ReceiptCard r={receipt}>{recTake}</ReceiptCard>}
          <MailGroup d={d} />
          <DocLinks id={d.id} version={d.status} />
          {(d.tags.some(x => x.name === 'unpaid') || ((d.doc_type === 'invoice' || d.doc_type === 'reminder') && d.amount != null)) && <PaymentBox id={d.id} version={d.tags.map(x => x.name).join()} />}
          <form className="card col" onSubmit={e => { e.preventDefault(); if (!amountBad && !readOnly) void save() }}>
            <fieldset disabled={readOnly} className="col plain">
            {field('title', t('title'))}
            <div className="kv first-wide">
              {field('correspondent', t('correspondent'))}
              <label className="f">{t('type')}
                <select className="field" value={form.doc_type ?? ''} onChange={e => setForm({ ...form, doc_type: e.target.value })}>
                  <option value="">–</option>
                  {types.map(x => <option key={x.id} value={x.code ?? x.name}>{typeName(x.code, x.name)}</option>)}
                </select>
              </label>
              {field('doc_date', t('date'), 'date')}
              {field('due_date', t('due'), 'date')}
              <label className="f">{t('amount')}<input className="field mono" inputMode="decimal" value={form.amount ?? ''} aria-invalid={amountBad} aria-describedby={amountBad ? 'amount-bad' : undefined}
                onChange={e => setForm({ ...form, amount: e.target.value })} />
                {amountBad && <span id="amount-bad" className="warn small">{t('amountInvalid', form.amount)}</span>}
              </label>
            </div>
            <div className="paper">
              <div className="row small"><b className="grow">📁 {t('paperOriginal')}</b>
                {d.asn == null
                  ? <button type="button" className="btn" disabled={busy} onClick={() => run(async () => { set(await api.assignAsn(d.id), true); changed('docs') }, t('saved'))}>{t('paperKeep')}</button>
                  : <>
                    {d.asn_label && <span className="chip mono" title={t('asnRange')}>{d.asn_label}</span>}
                    <a className="btn ghost" href={`/api/v1/paper/labels.pdf?start=${d.asn}&count=1${d.asn_range_id ? `&range_id=${d.asn_range_id}` : ''}`} target="_blank" rel="noreferrer">🏷 {t('paperLabel')}</a>
                  </>}
              </div>
              {qrAsnShown != null && !readOnly && (
                <div className="row small hint-row compact" role="note">
                  <span className="grow">▦ {t(qrAsn?.source === 'text' ? 'asnTextCheck' : 'asnQrCheck', qrAsnShown)}</span>
                  <button type="button" className="btn sm" disabled={busy} onClick={() => run(async () => { set(await api.apply(d.id, ['asn']), true); changed('docs') }, t('saved'))}>{t('apply')}</button>
                </div>
              )}
              <div className="kv">
                {field('asn', t('asn'), 'number')}
                {field('paper_location', t('paperPlace'))}
                {field('destroy_after', t('paperDestroy'), 'date')}
              </div>
            </div>
            <label className="f">{t('note')}<textarea className="field" value={form.note ?? ''} onChange={e => setForm({ ...form, note: e.target.value })} /></label>
            {!readOnly && <div className="row"><button className="btn primary" disabled={busy || amountBad}>{t('save')}</button></div>}
            </fieldset>
          </form>
          <CustomFields doc={d} readOnly={readOnly} onSaved={x => { set(x); changed('docs') }} />
          <div className="card col">
            <TagEditor disabled={readOnly} tags={d.tags} pool={pool} onAdd={(n, g) => tagOp(() => api.tag(d.id, [n], [], g))} onRemove={n => tagOp(() => api.tag(d.id, [], [n]))} />
            {tagSugs.length > 0 && !readOnly && <div className="tag-row"><span className="group">{t('suggestions')}</span>{tagSugs.map((s, i) => <SuggestChip key={s.name} s={s} index={i + 1} onTake={() => tagOp(() => api.tag(d.id, [s.name], [], s.group))} />)}</div>}
          </div>
          {!d.deleted_at && !appOwned && <DeadlineList docId={d.id} spaceId={d.space_id} items={d.deadlines ?? []} readOnly={readOnly}
            onChange={items => setD(x => ({ ...x, deadlines: items }))} />}
          {!d.deleted_at && <DocReminders id={d.id} spaceId={d.space_id} due={d.due_date} version={(d.deadlines ?? []).filter(x => x.status === 'accepted').map(x => x.id).join()} />}
          {!d.deleted_at && !appOwned && <DocTodos id={d.id} />}
          {Object.keys(d.fields ?? {}).filter(k => !k.startsWith('_')).length > 0 && (
            <div className="card"><div className="small muted">{t('fields')}</div>
              {Object.entries(d.fields).filter(([k]) => !k.startsWith('_')).map(([k, v]) => <div key={k} className="row small"><span className="lbl">{k}</span><span className="mono">{String(v)}</span></div>)}
            </div>
          )}
          <Versions doc={d} readOnly={readOnly} onDone={x => { set(x, true); changed('docs') }} />
          {(d.files.some(f => f.role !== 'main') || d.pdf_password || workingDiffers(d)) && <div className="card col">
            <div className="small muted">{t('files')}</div>
            <ul className="files" style={{ margin: 0, paddingLeft: 18 }}>
              {workingDiffers(d) && <li data-testid="working-file"><a href={workingUrl(d.id, !d.working?.viewable)} target="_blank" rel="noreferrer">{t('wkName')}</a> <span className="small muted">· {workingLabel(d)}</span></li>}
              {d.files.filter(f => f.role !== 'main').map(f => (
                <li key={f.id}><a href={fileUrl(f.id)} target="_blank" rel="noreferrer">{f.filename}</a> <span className="small muted">· {f.role === 'original' ? t('originalOf', f.original_of?.title ?? '') : f.role === 'source' ? t('cameraImage') : f.derived?.how === 'rendered' ? `${t('renderedCopy')} – ${renderedLabel(f)}` : f.derived && f.derived.how !== 'unlocked' ? t('derivedFile') : t('unlockedCopy')} · {fmtBytes(f.size_bytes)} · <span className="mono">{f.sha256.slice(0, 12)}…</span></span></li>
              ))}
            </ul>
            {d.pdf_password && <PdfPasswordNote pw={d.pdf_password} readOnly={readOnly} onForgotten={() => { api.get(d.id).then(x => set(x)).catch(toastError) }} />}
          </div>}
          <div className="card col">
            <div className="small muted">{t('text')} {d.text_source ? `· ${t('textSource')}: ${tMaybe(`ts_${d.text_source}`) ?? d.text_source}` : ''}</div>
            {hl && d.text
              ? <TextHits text={d.text} q={hl} onClear={() => setParams(p => { p.delete('q'); return p }, { replace: true })} />
              : <div className="textbox">{d.text || t('noText')}</div>}
          </div>
          <div className="card col">
            <div className="small muted">{t('history')}</div>
            {history.map((h, i) => (
              <div key={h.id} className="small row" style={{ gap: 4 }}><span className="mono">{fmtDate(h.at)}</span> · {h.action} · <span className="muted">{h.actor}</span>
                {/* a change of a batch: marked as such; its newest entry offers the undo of the whole batch */}
                {h.detail?.batch && <span className="chip mini" title={h.detail.batch}>{h.detail.undo ? t('histUndo') : t('histBatch')}</span>}
                {h.detail?.batch && !h.detail.undo && !readOnly && (me?.is_admin || h.actor === me?.login) && !history.slice(0, i).some(x => x.detail?.batch === h.detail?.batch) && <BatchUndoButton id={h.detail.batch} />}
              </div>
            ))}
          </div>
          <Link to="/documents" className="small">← {t('documents')}</Link>
          {mail && <SendMailDialog ids={[d.id]} title={d.title} onClose={() => setMail(false)} onDone={() => api.audit(d.id).then(r => setHistory(r.items)).catch(() => undefined)} />}
        </div>
      </div>
      {pagesOpen && <PagesDialog doc={d} onClose={() => setPagesOpen(false)} onChange={x => set(x)} />}
      {formOpen && <FormDialog d={d} onClose={() => setFormOpen(false)} onDone={x => set(x)} />}
      {asking && <AskPanel ids={[d.id]} title={d.title} onClose={() => setAsking(false)} />}
      {phone && <button type="button" className="fab" onClick={() => setActs(true)} aria-label={t('docActions')} aria-haspopup="dialog" data-testid="doc-actions">⋯</button>}
      {phone && acts && (
        <Dialog label={t('docActions')} onClose={() => setActs(false)} className="sheet-dlg">
          <div className="sheet doc-sheet" onClick={closeOnAction} data-testid="doc-sheet">{actions}</div>
        </Dialog>
      )}
    </section>
  )
}

/** What the working version holds, in one line: text layer, turned pages, active content left out – or that it is made. */
function workingLabel(d: DocDetail): string {
  const w = d.working
  if (!w || w.state === 'pending') return t('wkPending')
  const parts = [t('wkMachineMade')]
  if (w.from_einvoice) parts.push(t('wkFromEInvoice'))
  if (w.pages_with_text_layer.length) parts.push(t('wkTextLayer', pagesList(w.pages_with_text_layer)))
  if (w.turned.length) parts.push(t('wkTurned', pagesList(w.turned)))
  if (w.left_out.length) parts.push(t('wkLeftOut'))
  return parts.join(' · ')
}

/** 1, 2, 3, 5 → "1–3, 5" */
function pagesList(pages: number[]): string {
  const out: string[] = []
  for (let i = 0; i < pages.length; i++) {
    let j = i
    while (j + 1 < pages.length && pages[j + 1] === pages[j] + 1) j++
    out.push(j > i ? `${pages[i]}–${pages[j]}` : String(pages[i]))
    i = j
  }
  return out.join(', ')
}
