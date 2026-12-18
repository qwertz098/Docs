// Line symbols from the suite's icon set (Konventionen building block wb-icons, src/wb-icons.js): the main menu's
// and those of a document's actions and status. Drawn 1:1 on a 24 grid; 18 px in the layout, `big` the full 24 px.
// The style (fine, accent, grey, colour, solid) comes from data-icons on <html>, see lib/themes.ts.
import '../wb-icons.js'

declare global { interface Window { wbIcon?: ((name: string, extraClass?: string) => string) & { style(choice: string, scheme?: string): string; styles: string[] } } }

export const Icon = ({ name, big = false }: { name: string; big?: boolean }) => (
  <span className="icon" aria-hidden="true" dangerouslySetInnerHTML={{ __html: window.wbIcon?.(name, big ? 'wb-big' : undefined) ?? '' }} />
)

/** Docs' places and actions and the wb-icons name drawn for each. */
export const ICON = {
  stack: 'stack', documents: 'search', tasks: 'tasks', objects: 'home', scan: 'scanDoc', settings: 'settings',
  help: 'help', info: 'info', admin: 'admin', collapse: 'chevLeft', expand: 'chevRight', more: 'more',
  upload: 'upload', shared: 'inbox', waiting: 'clock', later: 'clock', check: 'check',
  // a document: its status (stack, folder, trash can) and its actions
  folder: 'folder', trash: 'trash', mail: 'mail', download: 'download', reply: 'reply', reread: 'reload',
  pages: 'sheets', form: 'pen', split: 'split', restore: 'restore', file: 'fileIn',
}
