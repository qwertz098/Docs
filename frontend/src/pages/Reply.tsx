// Reply to a letter: Docs reads the letter (sender, references, what it asks, deadline, language), asks the few things
// it cannot know (agree or object? which date?), writes a draft in the letter's language with the own address, and
// the person edits it, takes it as PDF or as text for a mail, and files it next to the letter, with a reminder if
// wanted. A language model is used only when one is set up; one outside the own network only after a yes per letter.
import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api, type DocDetail, type Draft, type DraftOut, type Letter, type ReplyAi, type ReplyPrep, type ReplyQuestion, type Target } from '../api'
import { HelpLink } from '../components/HelpLink'
import { ErrorBox, Load } from '../components/Load'
import { RecipientsField } from '../components/Recipients'
import { useTargets } from '../lib/recipients'
import { changed } from '../lib/events'
import { useBusy, useLoad, usePageTitle } from '../lib/hooks'
import { useMe } from '../lib/session'
import { toast, toastError } from '../lib/toast'
import { differs, useUnsaved } from '../lib/unsaved'
import { getLang, LANGUAGES, languageName, t, tMaybe } from '../i18n'

const REFS = ['customer_number', 'invoice_number', 'contract_number', 'file_reference'] as const
const lines = (s: string) => s.split('\n').map(x => x.trim()).filter(Boolean)

/** The text for a mail, as the server makes it (reply.as_text), from the draft as edited. */
function mailText(d: Draft): { subject: string; body: string } {
  const subject = [d.subject, d.references].filter(Boolean).join(' – ')
  const body = [d.salutation, d.body, [d.closing, d.signature].filter(Boolean).join('\n')].filter(x => x.trim()).join('\n\n') + '\n'
  return { subject, body }
}

function download(name: string, blob: Blob) {
  const a = document.createElement('a')
  a.href = URL.createObjectURL(blob)
  a.download = name
  document.body.appendChild(a)
  a.click()
  a.remove()
  setTimeout(() => URL.revokeObjectURL(a.href), 10_000)
}

export function ReplyPage() {
  const { id = '' } = useParams()
  const doc = useLoad(() => api.get(id), [id])
  usePageTitle(doc.data ? t('rpTitle', doc.data.title) : t('rpReply'))
  return (
    <section className="col" style={{ gap: 14, maxWidth: 980 }}>
      <div className="page-head"><h1>{doc.data ? t('rpTitle', doc.data.title) : t('rpReply')}</h1><HelpLink topic="documents" /></div>
      <Load state={doc}>{d => <ReplyEditor key={d.id} doc={d} />}</Load>
    </section>
  )
}

function AiLine({ ai, model, note }: { ai: ReplyAi; model: string; note?: string | null }) {
  if (ai === 'used') return <div className="small muted">✦ {t('rpAiUsed', model)}</div>
  if (ai === 'not_confirmed') return <div className="small note" role="note">{t('rpAiNotConfirmed')}</div>
  if (ai === 'error') return <div className="small warn-text" role="note">{t('rpAiError', note ?? '')}</div>
  return <div className="small muted">{t('rpAiOff')}</div>
}

function QuestionField({ q, value, set }: { q: ReplyQuestion; value: unknown; set: (v: unknown) => void }) {
  const label = q.text ?? tMaybe(`rpQ_${q.key}`) ?? q.key
  if (q.kind === 'choice') return (
    <fieldset className="col plain-fieldset" style={{ gap: 4, border: 0, padding: 0, margin: 0 }}>
      <legend className="small muted">{label}</legend>
      <div className="row">{q.options.map(o => (
        <label key={o} className="chip" style={{ cursor: 'pointer' }}><input type="radio" name={q.key} checked={value === o} onChange={() => set(o)} />{tMaybe(`rpStance_${o}`) ?? o}</label>
      ))}</div>
    </fieldset>
  )
  if (q.kind === 'bool') return <label className="row small"><input type="checkbox" checked={!!value} onChange={e => set(e.target.checked)} />{label}</label>
  if (q.kind === 'date') return <label className="f">{label}<input className="field" type="date" value={String(value ?? '')} onChange={e => set(e.target.value)} /></label>
  return <label className="f">{label}<textarea className="field" style={{ minHeight: 56 }} value={String(value ?? '')} onChange={e => set(e.target.value)} /></label>
}

function ReplyEditor({ doc }: { doc: DocDetail }) {
  const nav = useNavigate()
  const [prep, setPrep] = useState<ReplyPrep | null>(null)
  const [error, setError] = useState<unknown>(null)
  const [external, setExternal] = useState(false)  // the person said yes to the model outside the own network
  const [useAi, setUseAi] = useState(true)
  const [letter, setLetter] = useState<Letter | null>(null)
  const [answers, setAnswers] = useState<Record<string, unknown>>({})
  const [draft, setDraft] = useState<Draft | null>(null)
  const [meta, setMeta] = useState<Pick<DraftOut, 'ai' | 'ai_model' | 'ai_note' | 'pdf_ok' | 'font_needed'> | null>(null)
  const [remind, setRemind] = useState<{ on: boolean; day: string; message: string; to: Target[] }>({ on: false, day: '', message: '', to: [] })
  const [busy, run] = useBusy()
  const targets = useTargets(doc.space_id)
  const [saved, setSaved] = useState(false)
  useUnsaved(!saved && (draft !== null || differs(answers, {})))

  const read = (allow: boolean, ai = true) => {
    api.replyPrepare(doc.id, { ui_lang: getLang(), allow_external: allow, use_ai: ai }).then(p => {
      setPrep(p)
      setLetter({ language: p.language, recipient: p.recipient, references: p.references, letter_date: p.letter_date, request: p.request, deadline: p.deadline })
      if (p.deadline) setRemind(r => ({ ...r, on: true, day: p.deadline!, message: t('rpRemindDefault', doc.title) }))
    }, setError)
  }
  useEffect(() => { read(false) }, [doc.id])  // eslint-disable-line react-hooks/exhaustive-deps

  if (error) return <ErrorBox error={error} onRetry={() => { setError(null); read(external, useAi) }} />
  if (!prep || !letter) return <p className="muted loading" role="status">{t('rpReading')}</p>
  if (prep.ai === 'confirm' && useAi && !external) return (
    <div className="card col" role="alertdialog" aria-labelledby="rp-ext">
      <h2 id="rp-ext">{t('rpAiConfirmTitle', prep.ai_model)}</h2>
      <p className="small" style={{ margin: 0 }}>{t('rpAiConfirmText')}</p>
      <div className="row">
        <button className="btn primary" autoFocus onClick={() => { setExternal(true); read(true) }}>{t('rpAiYes')}</button>
        <button className="btn" onClick={() => setUseAi(false)}>{t('rpAiNo')}</button>
      </div>
    </div>
  )

  const write = () => run(async () => {
    const out = await api.replyDraft(doc.id, { ...letter, answers, use_ai: useAi, allow_external: external })
    const { ai, ai_model, ai_note, pdf_ok, font_needed, text: _t, mail_subject: _s, mail_body: _b, ...d } = out
    void _t; void _s; void _b
    setDraft(d)
    setMeta({ ai, ai_model, ai_note, pdf_ok, font_needed })
  })
  const shown = (q: ReplyQuestion) => !q.when || Object.entries(q.when).every(([k, vs]) => vs.includes(String(answers[k] ?? '')))
  const setRef = (k: string, v: string) => setLetter({ ...letter, references: { ...letter.references, [k]: v } })
  const mail = draft ? mailText(draft) : null
  const pdf = () => draft && run(async () => {
    const r = await api.replyRender(doc.id, draft)
    if (r.pdf_base64) download(r.filename, new Blob([Uint8Array.from(atob(r.pdf_base64), c => c.charCodeAt(0))], { type: 'application/pdf' }))
    else download(r.filename, new Blob([r.text], { type: 'text/plain;charset=utf-8' }))
  })
  const file = () => draft && run(async () => {
    const out = await api.replySave(doc.id, { draft, ...(remind.on && remind.day ? { remind_on: remind.day, remind_message: remind.message, remind_to: remind.to } : {}) })
    setSaved(true)
    changed('docs')
    if ((out as unknown as { status?: string }).status === 'open') { toast(t('rpProposed')); return }
    toast(t('rpFiled'))
    nav(`/documents/${out.id}`)
  })
  const area = (k: 'sender' | 'recipient', rows = 4) => (
    <label className="f">{t(k === 'sender' ? 'rpSender' : 'rpRecipient')}<textarea className="field" rows={rows} value={draft![k].join('\n')} onChange={e => setDraft({ ...draft!, [k]: e.target.value.split('\n') })} /></label>
  )
  const line = (k: keyof Draft, label: string) => (
    <label className="f">{label}<input className="field" value={String(draft![k])} onChange={e => setDraft({ ...draft!, [k]: e.target.value })} /></label>
  )
  return (
    <div className="col" style={{ gap: 14 }}>
      <AiLine ai={useAi ? prep.ai : 'off'} model={prep.ai_model} note={prep.ai_note} />
      {prep.own_address_missing && <div className="small note" role="note">{t('rpOwnMissing')} <Link to="/settings">{t('rpSetAddress')}</Link></div>}
      <div className="card col">
        <b>{t('rpLetter')}</b>
        <div className="kv">
          <label className="f">{t('rpLanguage')}
            <select className="field" value={letter.language} onChange={e => setLetter({ ...letter, language: e.target.value })}>
              {LANGUAGES.map(c => <option key={c} value={c}>{languageName(c)}</option>)}
            </select>
          </label>
          <label className="f">{t('rpLetterDate')}<input className="field" type="date" value={letter.letter_date ?? ''} onChange={e => setLetter({ ...letter, letter_date: e.target.value || null })} /></label>
          <label className="f">{t('rpRecipient')}<textarea className="field" rows={3} value={letter.recipient.join('\n')} onChange={e => setLetter({ ...letter, recipient: e.target.value.split('\n') })} /></label>
          <label className="f">{t('rpDeadline')}<input className="field" type="date" value={letter.deadline ?? ''} onChange={e => setLetter({ ...letter, deadline: e.target.value || null })} /></label>
          {REFS.map(k => <label key={k} className="f">{t(`rpRef_${k}`)}<input className="field mono" value={letter.references[k] ?? ''} onChange={e => setRef(k, e.target.value)} /></label>)}
        </div>
        <label className="f">{t('rpRequest')}<textarea className="field" style={{ minHeight: 56 }} value={letter.request} onChange={e => setLetter({ ...letter, request: e.target.value })} /></label>
      </div>
      <div className="card col">
        <b>{t('rpQuestions')}</b>
        {prep.questions.filter(shown).map(q => <QuestionField key={q.key} q={q} value={answers[q.key]} set={v => setAnswers({ ...answers, [q.key]: v })} />)}
        <div className="row"><button className="btn primary" disabled={busy} onClick={write}>{draft ? t('rpRewrite') : t('rpWrite')}</button></div>
      </div>
      {draft && meta && (
        <div className="card col">
          <div className="row"><b className="grow">{t('rpDraft')}</b></div>
          <AiLine ai={meta.ai} model={meta.ai_model} note={meta.ai_note} />
          <div className="kv">{area('sender')}{area('recipient')}</div>
          <div className="kv">{line('place_date', t('rpPlaceDate'))}{line('subject', t('rpSubject'))}</div>
          {line('references', t('rpReferences'))}
          {line('salutation', t('rpSalutation'))}
          <label className="f">{t('rpBody')}<textarea className="field" style={{ minHeight: 240 }} value={draft.body} onChange={e => setDraft({ ...draft, body: e.target.value })} /></label>
          <div className="kv">
            <label className="f">{t('rpClosing')}<textarea className="field" style={{ minHeight: 44 }} rows={2} value={draft.closing} onChange={e => setDraft({ ...draft, closing: e.target.value })} /></label>
            {line('signature', t('rpSignature'))}
          </div>
          {!meta.pdf_ok && <FontNote need={meta.font_needed} onLoaded={() => setMeta({ ...meta, pdf_ok: true, font_needed: null })} />}
          <div className="row">
            <button className="btn" disabled={busy || !lines(draft.body).length} onClick={pdf}>⬇ {meta.pdf_ok ? t('rpPdf') : t('rpTxt')}</button>
            <button className="btn" disabled={!mail} onClick={() => mail && navigator.clipboard?.writeText(`${mail.subject}\n\n${mail.body}`).then(() => toast(t('copied')), toastError)}>{t('rpCopyMail')}</button>
            {mail && <a className="btn" href={`mailto:?subject=${encodeURIComponent(mail.subject)}&body=${encodeURIComponent(mail.body)}`}>✉ {t('rpMail')}</a>}
          </div>
          <div className="col" style={{ gap: 6, borderTop: '1px solid var(--line)', paddingTop: 10 }}>
            <label className="row small"><input type="checkbox" checked={remind.on} onChange={e => setRemind({ ...remind, on: e.target.checked, day: remind.day || letter.deadline || '' })} />⏰ {t('rpRemind')}</label>
            {remind.on && <>
              <div className="row">
                <input className="field" type="date" style={{ width: 170 }} value={remind.day} onChange={e => setRemind({ ...remind, day: e.target.value })} aria-label={t('rmDay')} />
                <input className="field grow" style={{ minWidth: 160 }} value={remind.message} placeholder={t('message')} onChange={e => setRemind({ ...remind, message: e.target.value })} aria-label={t('message')} />
              </div>
              <RecipientsField value={remind.to} onChange={to => setRemind({ ...remind, to })} targets={targets.data} emptyLabel={t('rmMeDefault')} />
            </>}
            <div className="row"><button className="btn primary" disabled={busy || saved || !lines(draft.body).length || (remind.on && !remind.day)} onClick={file}>{t('rpFile')}</button>
              <span className="small muted">{t('rpFileHint')}</span></div>
          </div>
        </div>
      )}
    </div>
  )
}

/** Chinese and Japanese letters need the Noto font for a PDF (fourth review): an administrator loads it once here;
 *  everyone else reads who can. Without it the reply is a text file. */
function FontNote({ need, onLoaded }: { need?: string | null; onLoaded: () => void }) {
  const me = useMe()
  const [busy, run] = useBusy()
  if (!need) return <div className="small note" role="note">{t('rpNoPdf')}</div>
  return (
    <div className="small note col" role="note" style={{ gap: 6 }}>
      <span>{t(need === 'ja' ? 'rv4FontNeededJa' : 'rv4FontNeededZh')}</span>
      {me?.is_admin
        ? <div><button className="btn sm" disabled={busy} onClick={() => run(async () => { await api.installFont(need); onLoaded() }, t('rv4FontLoaded'))}>{t('rv4FontLoad')}</button></div>
        : <span className="muted">{t('rv4FontAskAdmin')}</span>}
    </div>
  )
}
