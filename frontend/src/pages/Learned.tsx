// Settings › Learned: everything Docs learned, per space the person may write – the words suggestions are recognised
// by, the ways recipients are written on letters of the shared inbox, the words the cost categories of objects are
// recognised by. Each entry
// can be deleted, each section of a space reset (with undo: the step runs when the undo time is over).
import { useEffect } from 'react'
import { useLocation } from 'react-router-dom'
import { api, type LearnedSpace, type Variant } from '../api'
import { Load } from '../components/Load'
import { changed } from '../lib/events'
import { fmtDate, typeName } from '../lib/docs'
import { kindName } from '../lib/objects'
import { useLoad } from '../lib/hooks'
import { afterUndo, useHidden } from '../lib/toast'
import { t, tMaybe, type Key } from '../i18n'
import { Link } from 'react-router-dom'

const KIND: Record<string, Key> = { tag: 'rv3LearnedKindTag', correspondent: 'rv3LearnedKindCorrespondent', doc_type: 'rv3LearnedKindType' }
/** Document types come as their code ("statement"): shown translated, like everywhere else (fourth review). */
const entryName = (e: { kind: string; name: string }) => (e.kind === 'doc_type' ? typeName(e.name, e.name) : e.name)

function Variants({ items, onForget, hidden }: { items: Variant[]; onForget: (v: Variant) => void; hidden: Set<string> }) {
  const shown = items.filter(v => !hidden.has(`lv:${v.id}`))
  if (!shown.length) return <div className="small muted">{t('rv3LearnedNone')}</div>
  return (
    <ul className="plain-list">
      {shown.map(v => (
        <li key={v.id} className="row small nowrap">
          <span className="grow break">„{v.variant}“ → <b>{v.name}</b> · {v.count > 0 ? t('rv3LearnedAssigned', v.count) : t('rv3LearnedSentBack', -v.count)} · {v.sure ? t('rv3LearnedSure') : t('rv3LearnedCandidate')}</span>
          <button className="btn icon sm ghost danger" aria-label={`${t('remove')}: ${v.variant}`} title={t('remove')} onClick={() => onForget(v)}>×</button>
        </li>
      ))}
    </ul>
  )
}

function SpaceCard({ sp, reload, hidden }: { sp: LearnedSpace; reload: () => void; hidden: Set<string> }) {
  const later = (text: string, key: string, fn: () => Promise<unknown>) => afterUndo(text, key, async () => { await fn(); changed('docs'); reload() })
  const reset = (section: 'suggestions' | 'variants' | 'costs') => later(t('rv3LearnedResetToast', sp.name), `lr:${sp.space_id}:${section}`, () => api.resetLearned(sp.space_id, section))
  const gone = (section: string) => hidden.has(`lr:${sp.space_id}:${section}`)
  const entries = gone('suggestions') ? [] : sp.suggestions.filter(e => !hidden.has(`le:${sp.space_id}:${e.key}`))
  const costs = gone('costs') ? [] : sp.costs.filter(c => !hidden.has(`le:${sp.space_id}:${c.key}`))
  const costName = (c: { kind: string; category: string; name: string }) => tMaybe(`obCat_${c.category}`) ?? c.name
  return (
    <div className="card col" style={{ gap: 10 }}>
      <h3 style={{ margin: 0 }}>{sp.name} <span className="small muted">{t(sp.kind === 'personal' ? 'rv3LearnedPersonal' : 'rv3LearnedEntity')}</span></h3>
      <div className="row"><b className="grow">{t('rv3LearnedSuggestions')}</b>{entries.length > 0 && <button className="btn sm ghost" onClick={() => reset('suggestions')}>{t('rv3LearnedReset')}</button>}</div>
      {entries.length === 0 ? <div className="small muted">{t('rv3LearnedNone')}</div> : (
        <div className="table-wrap">
          <table className="data-table small card-table">
            <thead><tr><th>{t('rv3LearnedEntry')}</th><th>{t('rv3LearnedWords')}</th><th>{t('rv3LearnedCounts')}</th><th /></tr></thead>
            <tbody>{entries.map(e => (
              <tr key={e.key} id={e.key}>
                <td><b>{entryName(e)}</b><div className="muted">{t(KIND[e.kind])}</div></td>
                <td className="break">{e.words.join(', ')}</td>
                <td>{t('rv3LearnedFrom', e.documents)}<br />{t('rv3LearnedUsed', e.used)}{e.last_used ? ` · ${fmtDate(e.last_used)}` : ''}<br />{t('rv3LearnedCorrected', e.corrected)}</td>
                <td><button className="btn icon sm ghost danger" aria-label={`${t('remove')}: ${entryName(e)}`} title={t('remove')}
                  onClick={() => later(t('rv3LearnedForgotToast', entryName(e)), `le:${sp.space_id}:${e.key}`, () => api.forgetLearned(sp.space_id, e.key))}>×</button></td>
              </tr>
            ))}</tbody>
          </table>
        </div>
      )}
      <div className="row"><b className="grow">{t('rv3LearnedVariants')}</b>{sp.variants.length > 0 && !gone('variants') && <button className="btn sm ghost" onClick={() => reset('variants')}>{t('rv3LearnedReset')}</button>}</div>
      <Variants items={gone('variants') ? [] : sp.variants} hidden={hidden} onForget={v => later(t('rv3LearnedForgotToast', v.variant), `lv:${v.id}`, () => api.forgetVariant(v.id))} />
      <div className="row"><b className="grow">{t('obLearned')}</b>{costs.length > 0 && <button className="btn sm ghost" onClick={() => reset('costs')}>{t('rv3LearnedReset')}</button>}</div>
      {costs.length === 0 ? <div className="small muted">{t('rv3LearnedNone')}</div> : (
        <div className="table-wrap">
          <table className="data-table small card-table">
            <thead><tr><th>{t('obCategory')}</th><th>{t('rv3LearnedWords')}</th><th>{t('rv3LearnedCounts')}</th><th /></tr></thead>
            <tbody>{costs.map(c => (
              <tr key={c.key} id={c.key}>
                <td><b>{costName(c)}</b><div className="muted">{kindName(c.kind, c.kind_name)}</div></td>
                <td className="break">{c.words.join(', ')}</td>
                <td>{t('obLearnedFrom', c.documents)}<br />{t('rv3LearnedCorrected', c.corrected)}</td>
                <td><button className="btn icon sm ghost danger" aria-label={`${t('remove')}: ${costName(c)}`} title={t('remove')}
                  onClick={() => later(t('rv3LearnedForgotToast', costName(c)), `le:${sp.space_id}:${c.key}`, () => api.forgetLearned(sp.space_id, c.key))}>×</button></td>
              </tr>
            ))}</tbody>
          </table>
        </div>
      )}
    </div>
  )
}

export function LearnedPage() {
  const state = useLoad(() => api.learned(), [], ['docs'])
  const hidden = useHidden()
  const { hash } = useLocation()
  useEffect(() => {  // "why this suggestion?" links straight to the entry
    if (hash && state.data) document.getElementById(decodeURIComponent(hash.slice(1)))?.scrollIntoView({ block: 'center' })
  }, [hash, state.data])
  return (
    <section className="col" style={{ gap: 14, maxWidth: 980 }}>
      <div className="small muted">{t('rv3LearnedHint')}</div>
      <Load state={state}>{data => <>
        {data.spaces.map(sp => <SpaceCard key={sp.space_id} sp={sp} reload={state.reload} hidden={hidden} />)}
        {data.all_variants && (
          <div className="card col" style={{ gap: 8 }}>
            <b>{t('rv3LearnedAllVariants')}</b>
            <span className="small muted">{t('rv3LearnedAllVariantsHint')}</span>
            <Variants items={data.all_variants} hidden={hidden} onForget={v => afterUndo(t('rv3LearnedForgotToast', v.variant), `lv:${v.id}`, async () => { await api.forgetVariant(v.id); state.reload() })} />
          </div>
        )}
        <div className="card col small" style={{ gap: 4 }}>
          <b>{t('rv3LearnedRules')}</b>
          <span className="muted">{t('rv3LearnedRulesHint')} <Link to="/settings/filing">{t('filing')}</Link></span>
        </div>
      </>}</Load>
    </section>
  )
}
