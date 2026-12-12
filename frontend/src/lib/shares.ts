// What the share dialogs of both apps have in common (components/ShareIn.tsx, components/IntakeShareIn.tsx): the
// shares waiting for the dialog, closing without an answer (nothing is sent), and sending. No sign-in code here: the
// intake app uses it too.
import { useEffect, useRef, useState } from 'react'
import { asking, currentOwner, flush, pending, postpone, update, type Pending } from '../capture/queue'
import { t } from '../i18n'
import { changed } from './events'
import { toast } from './toast'

/** Send what may go up now; says whether it arrived or waits for the connection. */
export async function sendShares() {
  const r = await flush()
  if (r.sent) { toast(t('uploaded', r.sent)); changed('docs', 'counts') } else if (!r.failed) toast(t('shareInQueued'))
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
