// Signing out on a shared device (M5): the person's own waiting scans are not left for the next one. Asked first:
// send them now, keep them on this device for oneself (they are only ever sent under one's own account), or delete
// them. Then the device forgets the person's intake link and the scan being worked on, and the session ends.
import { chooseDialog, confirmDialog } from '../components/Dialog'
import { flush, forgetDevice, loadDraft, ownPending, remove } from '../capture/queue'
import { t } from '../i18n'
import { logout } from './session'
import { resetTargetSpace } from './space'
import { toast } from './toast'

export async function signOut(all = false): Promise<void> {
  let mine = await ownPending().catch(() => [])
  if (mine.length) {
    const choice = await chooseDialog(t('rvSignOutScans', mine.length), [
      { value: 'send', label: t('rvSignOutSend') }, { value: 'keep', label: t('rvSignOutKeep') }, { value: 'delete', label: t('rvSignOutDelete'), danger: true },
    ], t('rvSignOutScansHint'))
    if (choice === null) return
    if (choice === 'send') {
      const r = await flush(true)
      mine = await ownPending().catch(() => [])
      if (r.sent) toast(t('sent'))
      if (mine.length && !(await confirmDialog(t('rvSignOutStillWaiting', mine.length), { text: t('rvSignOutScansHint'), ok: t('signOut') }))) return
    } else if (choice === 'delete') {
      for (const p of mine) await remove(p.id)
    }
  }
  // the scan being worked on (pages not sent yet) is deleted with the sign-out: only after asking (third review)
  const draft = await loadDraft()
  if (draft?.pages.length && !(await confirmDialog(t('rv3SignOutDraft', draft.pages.length), { text: t('rv3SignOutDraftHint'), ok: t('signOut') }))) return
  await forgetDevice()
  resetTargetSpace() // the next person starts in their own space (fourth review F1)
  await logout(all)
}
