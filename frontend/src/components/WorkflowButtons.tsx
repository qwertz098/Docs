import { useEffect, useState } from 'react'
import { api, type DocDetail } from '../api'
import { wfName } from '../lib/docs'
import { useBusy } from '../lib/hooks'
import { toast } from '../lib/toast'

/** Button workflows that fit this document (e.g. “Paid”), from the workflow toolbox. */
export function WorkflowButtons({ id, version, onDone }: { id: string; version?: string; onDone: (d: DocDetail) => void }) {
  const [items, setItems] = useState<{ id: string; name: string }[]>([])
  const [busy, run] = useBusy()
  useEffect(() => { api.buttons(id).then(r => setItems(r.items)).catch(() => setItems([])) }, [id, version])
  return <>{items.map(b => (
    <button key={b.id} className="btn primary" disabled={busy} onClick={() => run(async () => { const d = await api.press(id, b.id); toast(`${wfName(b.name)}: ${d.title}`); onDone(d) })}>✓ {wfName(b.name)}</button>
  ))}</>
}
