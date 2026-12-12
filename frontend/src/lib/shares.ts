// What the share dialogs of both apps have in common (components/ShareIn.tsx, components/IntakeShareIn.tsx): the
// shares waiting for the dialog, closing without an answer (nothing is sent), and sending. No sign-in code here: the
// intake app uses it too.
import { useEffect, useRef, useState } from 'react'
import { asking, currentOwner, flush, pending, postpone, release, remove, update, uploadLimitMb, type Pending } from '../capture/queue'
import { shareCheck, type Refusal } from '../capture/share-check'
import { t } from '../i18n'
import { changed } from './events'
import { toast } from './toast'

/** Send what may go up now; says whether it arrived or waits for the connection. */
export async function sendShares() {
  const r = await flush()
  if (r.sent) { toast(t('uploaded', r.sent)); changed('docs', 'counts') } else if (!r.failed) toast(t('shareInQueued'))
}

/** Why Docs would not take a shared file: what the service worker found, else checked here (type, the upload limit). */
export function refusalOf(p: Pending): Refusal {
  if (!p.share || p.share.note) return ''
  if (p.share.refused) return p.share.refused
  return shareCheck(p.share.name, p.share.type, p.share.blob.size, uploadLimitMb() * 1024 * 1024)
}

/** Closing without an answer: nothing is sent, the shares wait unsent in the list of waiting scans. */
export async function keepShares(items: Pending[]) {
  for (const p of items) await update(postpone(p))
  toast(t('shareInKept'))
}

/** The shares waiting for the dialog, kept up to date; `before` runs first (the app offers unclaimed shares there). */
export function useAsking(who: string | null, before?: () => Promise<void>): [Pending[], () => void] {
  const [open, setOpen] = useState<Pending[]>([])
  const busy = useRef(false)
  useEffect(() => {
    const look = async () => {
      if (busy.current) return
      busy.current = true
      try {
        await before?.()
        const mine = (await pending()).filter(p => asking(p, who ?? currentOwner()))
        setOpen(o => (o.length ? o : mine))
      } catch { /* no IndexedDB: nothing was shared into it */ } finally { busy.current = false }
    }
    look()
    window.addEventListener('docs:queue', look)
    return () => window.removeEventListener('docs:queue', look)
  }, [who, before])
  return [open, () => setOpen([])]
}

/** Sends what Docs takes; what it would refuse is deleted from the phone (it never goes up). */
export async function sendOrDrop(items: Pending[], changes: (p: Pending) => Partial<Pending>) {
  let dropped = 0
  for (const p of items) {
    if (refusalOf(p)) { await remove(p.id); dropped++ } else await update(release(p, changes(p)))
  }
  if (dropped) toast(t('rv4ShareDropped', dropped))
  return items.length - dropped
}
