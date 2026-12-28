// Files onto the stack: the one way every upload button, the drop zone and "Open with" take.
import { api } from '../api'
import { t } from '../i18n'
import { changed } from './events'
import { getMe } from './session'
import { targetSpace, targetSpaceName } from './space'
import { toast, toastError } from './toast'
import { uploadedText } from './uploaded'

/** Files onto the stack (button, drag and drop, "Open with", the phone's "More"). */
export async function uploadFiles(files: File[]) {
  if (!files.length) return
  toast(t('uploading'))
  try {
    const spaces = getMe()?.spaces
    const r = await api.upload(files, targetSpace(spaces))
    if (r.added.length) toast(uploadedText(r.added.length, targetSpaceName(spaces)))
    // a file Docs already has is no fault: said by its name, with the way to the document (not its technical id)
    const known = r.errors.filter(e => e.code === 'duplicate' && e.document_id), failed = r.errors.filter(e => !known.includes(e))
    if (known.length) toast(t('uploadKnown', known.map(e => e.filename).join(', ')), undefined,
      known.slice(0, 3).map(e => ({ to: `/documents/${e.document_id}`, label: known.length > 1 ? e.filename : t('open') })))
    if (failed.length) toastError(`${t('uploadErrors')}: ${failed.map(e => `${e.filename}: ${e.code === 'quarantined' ? t('quarantinedFile') : e.message}`).join('; ')}`)
    changed('docs', 'counts')
  } catch (e) { toastError(e) }
}
