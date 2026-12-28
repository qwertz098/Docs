// Line symbols from the suite's icon set (Konventionen building block wb-icons, src/wb-icons.js): the main menu's
// and those of a document's actions and status. Drawn 1:1 on a 24 grid; 18 px in the layout, `big` the full 24 px.
// The style (fine, accent, grey, colour, solid) comes from data-icons on <html>, see lib/themes.ts.
import '../wb-icons.js'

declare global { interface Window { wbIcon?: ((name: string, extraClass?: string) => string) & { style(choice: string, scheme?: string): string; styles: string[] } } }

// Docs' own drawings in the same manner (24 grid, an outline over one tone), for places the suite's set has no symbol
// for yet; candidates for the building block wb-icons (README).
const LOCAL: Record<string, string> = {
  stats: '<rect class="t-teal" x="10" y="6" width="4" height="14" rx="1"/><path d="M3.5 20h17"/><rect x="5" y="11" width="4" height="9" rx="1"/>'
    + '<rect x="10" y="6" width="4" height="14" rx="1"/><rect x="15" y="9" width="4" height="11" rx="1"/>',
}

function draw(name: string, extra?: string): string {
  const wb = window.wbIcon
  if (!wb) return ''
  if (!LOCAL[name]) return wb(name, extra)
  const body = (wb as unknown as { crisp?: (b: string) => string }).crisp?.(LOCAL[name]) ?? LOCAL[name]
  return `<svg class="wb-ico h-teal${extra ? ` ${extra}` : ''}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1" `
    + `stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${body}</svg>`
}

export const Icon = ({ name, big = false }: { name: string; big?: boolean }) => (
  <span className="icon" aria-hidden="true" dangerouslySetInnerHTML={{ __html: draw(name, big ? 'wb-big' : undefined) }} />
)

/** Docs' places and actions and the wb-icons name drawn for each. */
export const ICON = {
  stack: 'stack', documents: 'search', stats: 'stats', tasks: 'tasks', objects: 'home', scan: 'scanDoc', settings: 'settings',
  help: 'help', info: 'info', admin: 'admin', collapse: 'chevLeft', expand: 'chevRight', more: 'more',
  upload: 'upload', shared: 'inbox', waiting: 'clock', later: 'clock', check: 'check',
  // a document: its status (stack, folder, trash can) and its actions
  folder: 'folder', trash: 'trash', mail: 'mail', download: 'download', reply: 'reply', reread: 'reload',
  pages: 'sheets', form: 'pen', split: 'split', restore: 'restore', file: 'fileIn',
}
