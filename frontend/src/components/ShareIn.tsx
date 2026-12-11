// Shares from the phone's share menu (Android), taken into the waiting queue by the service worker (public/share-sw.js).
// In the shell: a share made while nobody was known on this device is offered to the person who signs in, with a clear
// question (theirs / not theirs / delete); then a short dialog asks for title, tags and space and sends. Closing the
// dialog sends the share as it is. Without a connection it waits and goes up later, only under the owner's account.
import { useEffect, useRef, useState } from 'react'
import { asking, claimable, currentOwner, flush, pending, remove, update, type Pending } from '../capture/queue'
import { fmtBytes, t } from '../i18n'
import { changed } from '../lib/events'
import { useMe, type Me } from '../lib/session'
import { toast, toastError } from '../lib/toast'
import { chooseDialog, Dialog } from './Dialog'

/** Writable spaces besides the own personal one (that is the default: the stack). */
const otherSpaces = (me: Me | null) => (me?.spaces ?? []).filter(s => (s.access === 'write' || s.access === 'owner') && !(s.kind === 'personal' && s.access === 'owner'))

async function send() {
  const r = await flush()
  if (r.sent) { toast(t('uploaded', r.sent)); changed('docs', 'counts') } else if (!r.failed) toast(t('shareInQueued'))
}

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
  const [open, setOpen] = useState<Pending[]>([])
  const busy = useRef(false)
  useEffect(() => {
    const look = async () => {
      if (busy.current) return
      busy.current = true
      try {
        const all = await pending()
        if (me) await offer(all.filter(p => claimable(p, me.id)), me)
        const who = me?.id ?? currentOwner()
        const mine = (await pending()).filter(p => asking(p, who))
        setOpen(o => (o.length ? o : mine))
      } catch { /* no IndexedDB: nothing was shared into it */ } finally { busy.current = false }
    }
    look()
    window.addEventListener('docs:queue', look)
    return () => window.removeEventListener('docs:queue', look)
  }, [me])
  if (!open.length) return null
  return <ShareDialog key={open.map(p => p.id).join()} items={open} me={me} onDone={() => setOpen([])} />
}

function ShareDialog({ items, me, onDone }: { items: Pending[]; me: Me | null; onDone: () => void }) {
  const one = items.length === 1 ? items[0] : null
  const [title, setTitle] = useState(one ? one.title || (one.share?.name ?? '').replace(/\.[^.]+$/, '') : '')
  const [tags, setTags] = useState('')
  const [space, setSpace] = useState('')
  const spaces = otherSpaces(me)
  const finish = async (edit: boolean) => {
    try {
      for (const p of items) {
        if (!p.share) continue
        const keep = edit ? { title: one ? title.trim() : p.title, tags: tags.trim(), space: space || undefined } : {}
        await update({ ...p, ...keep, share: { ...p.share, ask: false } })
      }
      onDone()
      await send()
    } catch (e) { onDone(); toastError(e) }
  }
  return (
    <Dialog labelledBy="share-in-title" onClose={() => { finish(false) }} className="share-in">
      <form className="col" style={{ gap: 10 }} onSubmit={e => { e.preventDefault(); finish(true) }}>
        <h2 id="share-in-title" style={{ margin: 0 }}>{t('shareInTitle', items.length)}</h2>
        <ul className="small muted" style={{ margin: 0, paddingLeft: 18 }}>
          {items.map(p => <li key={p.id} className="ellipsis">{p.share?.note ? `${t('shareInNote')}: ` : ''}{p.share?.name} · {fmtBytes(p.share?.blob.size ?? 0)}</li>)}
        </ul>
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
          <button type="button" className="btn ghost" onClick={() => { finish(false) }}>{t('shareInAsIs')}</button>
          <button className="btn primary">{t('shareInSend')}</button>
        </div>
      </form>
    </Dialog>
  )
}
