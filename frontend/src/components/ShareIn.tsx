// Shares from the phone's share menu (Android), taken into the waiting queue by the service worker (public/share-sw.js).
// Nothing is sent before the person says so. In the app: a share made while nobody was known on this device is
// offered to the person who signs in, with a clear question (theirs / not theirs / delete); then a short dialog asks
// for title, tags and space – "Send" or "Send as it is". Closing the dialog sends nothing: the share stays under
// "Waiting scans" as not sent yet, with Send and Delete there. In the intake app the dialog only names the files
// (components/IntakeShareIn.tsx: Send / Delete). Without a connection a sent share waits and goes up later, only under
// the owner's account.
import { useCallback, useState } from 'react'
import { claimable, pending, remove, update, type Pending } from '../capture/queue'
import { t } from '../i18n'
import { useMe, type Me } from '../lib/session'
import { keepShares, refusalOf, sendOrDrop, sendShares, useAsking } from '../lib/shares'
import { toastError } from '../lib/toast'
import { chooseDialog, Dialog } from './Dialog'
import { SharedFiles, ShareOrigin } from './IntakeShareIn'

/** Writable spaces besides the own personal one (that is the default: the stack). */
const otherSpaces = (me: Me | null) => (me?.spaces ?? []).filter(s => (s.access === 'write' || s.access === 'owner') && !(s.kind === 'personal' && s.access === 'owner'))

/** Unclaimed shares: asked once per sign-in and session; a person alone without sign-in takes them without a question. */
const asked = new Set<string>()
async function offer(list: Pending[], me: Me) {
  const fresh = list.filter(p => !asked.has(`${me.id}:${p.id}`))
  if (!fresh.length) return
  fresh.forEach(p => asked.add(`${me.id}:${p.id}`))
  const choice = me.auth === 'none' ? 'mine' : await chooseDialog(t('shareInClaimTitle', fresh.length), [
    { value: 'mine', label: t('shareInClaimMine', me.name) }, { value: 'other', label: t('shareInClaimOther') }, { value: 'delete', label: t('delete'), danger: true },
  ], `${fresh.map(p => p.share?.name).join(', ')}\n\n${t('shareInClaimHint')}`)
  for (const p of fresh) {
    if (choice === 'mine') await update({ ...p, owner: me.id })
    else if (choice === 'other' && p.share) await update({ ...p, share: { ...p.share, declined: [...(p.share.declined ?? []), me.id] } })
    else if (choice === 'delete') await remove(p.id)
  }
}

export function ShareIn() {
  const me = useMe()
  const claim = useCallback(async () => { if (me) await offer((await pending()).filter(p => claimable(p, me.id)), me) }, [me])
  const [open, done] = useAsking(me?.id ?? null, claim)
  if (!open.length) return null
  return <ShareDialog key={open.map(p => p.id).join()} items={open} me={me} onDone={done} />
}

function ShareDialog({ items, me, onDone }: { items: Pending[]; me: Me | null; onDone: () => void }) {
  const one = items.length === 1 ? items[0] : null
  const [title, setTitle] = useState(one ? one.title || (one.share?.name ?? '').replace(/\.[^.]+$/, '') : '')
  const [tags, setTags] = useState('')
  const [space, setSpace] = useState('')
  const spaces = otherSpaces(me)
  const finish = async (how: 'details' | 'asis' | 'later') => {
    try {
      if (how === 'later') { await keepShares(items); onDone(); return }
      const sending = await sendOrDrop(items, p => (how === 'details' ? { title: one ? title.trim() : p.title, tags: tags.trim(), space: space || undefined } : {}))
      onDone()
      if (sending) await sendShares()
    } catch (e) { onDone(); toastError(e) }
  }
  return (
    <Dialog labelledBy="share-in-title" onClose={() => { finish('later') }} className="share-in">
      <form className="col" style={{ gap: 10 }} onSubmit={e => { e.preventDefault(); finish('details') }}>
        <h2 id="share-in-title" style={{ margin: 0 }}>{t('shareInTitle', items.length)}</h2>
        <SharedFiles items={items} />
        <ShareOrigin items={items} />
        {one && <label className="f">{t('title')}<input className="field" value={title} onChange={e => setTitle(e.target.value)} /></label>}
        <label className="f">{t('tags')}<input className="field" value={tags} placeholder={t('tagsExample')} onChange={e => setTags(e.target.value)} /></label>
        {spaces.length > 0 && (
          <label className="f">{t('shareInSpace')}
            <select className="field" value={space} onChange={e => setSpace(e.target.value)}>
              <option value="">{t('shareInSpaceStack')}</option>
              {spaces.map(s => <option key={s.id} value={s.id}>{s.name}</option>)}
            </select>
          </label>
        )}
        <p className="small muted" style={{ margin: 0 }}>{t('shareInHint')}</p>
        <div className="row dlg-actions">
          <button type="button" className="btn ghost" onClick={() => { finish('later') }}>{t('shareInLater')}</button>
          {items.every(p => refusalOf(p)) ? <button type="button" className="btn danger" onClick={() => { finish('asis') }}>{t('delete')}</button> : <>
            <button type="button" className="btn" onClick={() => { finish('asis') }}>{t('shareInAsIs')}</button>
            <button className="btn primary">{t('shareInSend')}</button></>}
        </div>
      </form>
    </Dialog>
  )
}
