// The administration's tabs (pages/Admin.tsx, only for the administrator role). Until 2026-12-14 they were a group in
// Settings; /settings/<tab> still leads to /admin/<tab> (help, notifications, the desktop app, bookmarks).
import type { Key } from '../i18n'

export const ADMIN_TABS: [string, Key][] = [['people', 'people'], ['ai', 'ai'], ['backup', 'backups'], ['import', 'importNav'], ['quarantine', 'quarantine'], ['apps', 'appsNav'], ['bank-codes', 'bankCodes'], ['ocr-languages', 'ocrLangNav']]
export const isAdminTab = (tab: string) => ADMIN_TABS.some(([k]) => k === tab)
