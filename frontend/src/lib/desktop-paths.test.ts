// The desktop app (desktop/ui/app.js) opens pages of Docs by path ("Text recognition languages", "Backup"). Those
// paths must be real pages of this web app: a tab of Settings or of the administration that exists, not a page that
// was renamed or moved.
import { describe, expect, it } from 'vitest'
import desktopApp from '../../../desktop/ui/app.js?raw'
import settings from '../pages/Settings.tsx?raw'
import { ADMIN_TABS, isAdminTab } from './admin'

const tabs = new Set([...settings.matchAll(/\['([a-z-]*)', '[A-Za-z0-9]+'\]/g)].map(m => m[1]))

describe('paths the desktop app opens', () => {
  const paths = [...desktopApp.matchAll(/invoke\('open_docs', \{[^}]*path: '([^']+)'/g)].map(m => m[1])

  it('finds the buttons and the tabs', () => {
    expect(paths).toContain('/admin/ocr-languages')
    expect(tabs.has('') && tabs.has('sources')).toBe(true)
    expect(ADMIN_TABS.map(([k]) => k)).toEqual(expect.arrayContaining(['ocr-languages', 'backup']))
  })

  it.each(paths)('%s is a page of the web app', p => {
    const m = /^\/(settings|admin)(?:\/([a-z-]+))?$/.exec(p)
    expect(m, p).not.toBeNull()
    if (m![1] === 'admin') expect(isAdminTab(m![2] ?? ''), p).toBe(true)
    else expect(tabs.has(m![2] ?? '') && !isAdminTab(m![2] ?? ''), p).toBe(true)
  })

  it('old addresses of administration tabs lead to the administration', () => {
    expect(settings).toMatch(/isAdminTab\(tab\)\) return <Navigate to=\{`\/admin\/\$\{tab\}/)
  })
})
