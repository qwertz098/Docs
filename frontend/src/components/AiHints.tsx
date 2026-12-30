// Settings › Filing › AI hints (ai_hints.py): short free texts for the AI per space and/or document type ("invoices of
// X are always electricity"), used in the prompts of suggestions, custom fields, deadlines and questions. Shared
// settings: with several people only administrators change them; everyone sees the ones of their spaces.
import { useState } from 'react'
import { api, type AiHint, type Named } from '../api'
import { Load } from './Load'
import { typeName } from '../lib/docs'
import { useBusy, useLoad } from '../lib/hooks'
import { useMe } from '../lib/session'
import { afterUndo, useHidden } from '../lib/toast'
import { t } from '../i18n'

type Draft = { space_id: string; doc_type: string; text: string }

function HintRow({ h, edit, spaces, types, onSaved }: { h: AiHint; edit: boolean; spaces: { id: string; name: string }[]; types: Named[]; onSaved: () => void }) {
  const [x, setX] = useState<Draft>({ space_id: h.space_id ?? '', doc_type: h.doc_type ?? '', text: h.text })
  const [busy, run] = useBusy()
  const dirty = x.text !== h.text || x.space_id !== (h.space_id ?? '') || x.doc_type !== (h.doc_type ?? '')
  return (
    <div className="col ai-hint" style={{ gap: 6 }} data-testid="ai-hint">
      <div className="row">
        <select className="field" style={{ width: 180 }} value={x.space_id} disabled={!edit} aria-label={t('spaces')} onChange={e => setX({ ...x, space_id: e.target.value })}>
          <option value="">{t('ahAllSpaces')}</option>
          {spaces.map(s => <option key={s.id} value={s.id}>{s.name}</option>)}
        </select>
        <select className="field" style={{ width: 180 }} value={x.doc_type} disabled={!edit} aria-label={t('type')} onChange={e => setX({ ...x, doc_type: e.target.value })}>
          <option value="">{t('ahAllTypes')}</option>
          {types.map(d => <option key={d.id} value={d.code ?? ''}>{typeName(d.code, d.name)}</option>)}
        </select>
        <span className="grow small muted">{h.updated_by ?? ''}</span>
        {edit && <button type="button" className="btn icon ghost danger" aria-label={`${t('remove')}: ${h.text.slice(0, 40)}`} title={t('remove')}
          onClick={() => afterUndo(t('removedToast', h.text.slice(0, 40)), h.id, async () => { await api.deleteAiHint(h.id); onSaved() })}>×</button>}
      </div>
      <textarea className="field" rows={2} maxLength={1000} value={x.text} disabled={!edit} aria-label={t('ahText')} onChange={e => setX({ ...x, text: e.target.value })} />
      {edit && dirty && <div className="row"><button type="button" className="btn primary sm" disabled={busy || !x.text.trim()}
        onClick={() => run(async () => { await api.saveAiHint({ id: h.id, space_id: x.space_id || null, doc_type: x.doc_type || null, text: x.text.trim() }); onSaved() }, t('saved'))}>{t('save')}</button></div>}
    </div>
  )
}

export function AiHintsSettings({ edit }: { edit: boolean }) {
  const me = useMe()
  const spaces = (me?.spaces ?? []).filter(s => s.kind === 'personal' || s.kind === 'entity')
  const state = useLoad(async () => {
    const [h, d] = await Promise.all([api.aiHints(), api.docTypes()])
    return { hints: h.items, types: d.items }
  }, [])
  const hidden = useHidden()
  const [nu, setNu] = useState<Draft>({ space_id: '', doc_type: '', text: '' })
  const [busy, run] = useBusy()
  return (
    <div className="col" style={{ gap: 14 }}>
      <p className="small muted" style={{ margin: 0 }}>{t('ahHint')}</p>
      <Load state={state}>{({ hints, types }) => (
        <div className="col" style={{ gap: 12 }}>
          {edit && (
            <form className="card col" style={{ gap: 6 }} onSubmit={e => {
              e.preventDefault()
              if (nu.text.trim()) void run(async () => { await api.saveAiHint({ space_id: nu.space_id || null, doc_type: nu.doc_type || null, text: nu.text.trim() }); setNu({ space_id: '', doc_type: '', text: '' }); state.reload() }, t('saved'))
            }}>
              <div className="row">
                <select className="field" style={{ width: 180 }} value={nu.space_id} aria-label={t('spaces')} onChange={e => setNu({ ...nu, space_id: e.target.value })}>
                  <option value="">{t('ahAllSpaces')}</option>
                  {spaces.map(s => <option key={s.id} value={s.id}>{s.name}</option>)}
                </select>
                <select className="field" style={{ width: 180 }} value={nu.doc_type} aria-label={t('type')} onChange={e => setNu({ ...nu, doc_type: e.target.value })}>
                  <option value="">{t('ahAllTypes')}</option>
                  {types.map(d => <option key={d.id} value={d.code ?? ''}>{typeName(d.code, d.name)}</option>)}
                </select>
              </div>
              <textarea className="field" rows={2} maxLength={1000} value={nu.text} placeholder={t('ahExample')} aria-label={t('ahText')} onChange={e => setNu({ ...nu, text: e.target.value })} />
              <div className="row"><button className="btn" disabled={busy || !nu.text.trim()}>{t('ahAdd')}</button></div>
            </form>
          )}
          <div className="card col list-card" style={{ gap: 14 }}>
            {hints.filter(h => !hidden.has(h.id)).map(h => <HintRow key={h.id + (h.updated_at ?? '')} h={h} edit={edit} spaces={spaces} types={types} onSaved={state.reload} />)}
            {hints.length === 0 && <p className="muted" style={{ margin: 0 }}>{t('ahEmpty')}</p>}
          </div>
        </div>
      )}</Load>
    </div>
  )
}
