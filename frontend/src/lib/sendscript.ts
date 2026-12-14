// The folder script (Kristian 2026-12-14: „ein bat bzw. sh skript … welches den aktuellen ordner an eine consume url
// … schickt"): tools/docs-send.bat and tools/docs-send.sh, downloaded from Settings › Sources with the person's intake
// link in their DOCS_URL line. The text comes from tools/ itself (one source), bundled as raw text.
import batText from '../../../tools/docs-send.bat?raw'
import shText from '../../../tools/docs-send.sh?raw'
import { saveBlob } from './http'

export type ScriptKind = 'bat' | 'sh'

export const SCRIPT_NAME: Record<ScriptKind, string> = { bat: 'docs-send.bat', sh: 'docs-send.sh' }

/** The script with `link` in its DOCS_URL line; the Windows one with CRLF line ends (cmd needs them, whatever line
 *  ends the checkout gave the bundled file). */
export function folderScript(kind: ScriptKind, link: string, template: string = kind === 'bat' ? batText : shText): string {
  if (!/^https?:\/\/[^\s"'`\\]+$/.test(link)) throw new Error(`Not a link for the folder script: ${link}`)
  const lf = template.replace(/\r\n/g, '\n')
  // the link inside cmd's quotes (% doubled) or inside the shell's single quotes; a function, so $ in it stays $
  const [line, filled] = kind === 'bat'
    ? [/^set "DOCS_URL="$/m, () => `set "DOCS_URL=${link.replace(/%/g, '%%')}"`]
    : [/^DOCS_URL=""$/m, () => `DOCS_URL='${link}'`]
  if (!line.test(lf)) throw new Error('The folder script has no DOCS_URL line.')
  const out = lf.replace(line, filled)
  return kind === 'bat' ? out.replace(/\n/g, '\r\n') : out
}

/** Download the script for this link. */
export function saveFolderScript(kind: ScriptKind, link: string) {
  const type = kind === 'bat' ? 'application/x-bat' : 'application/x-sh'
  saveBlob(new Blob([folderScript(kind, link)], { type }), SCRIPT_NAME[kind])
}
