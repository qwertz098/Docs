// The toast after an upload names the space the files went to, unless it is the person's own (fourth review F1).
import { t } from '../i18n'

export const uploadedText = (n: number, space: string | null) => (space ? t('rv4UploadedTo', n, space) : t('uploaded', n))
