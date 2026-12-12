// The desktop app (desktop/ui/app.js) opens pages of Docs by path ("Text recognition languages", "Backup"). Those
// paths must be real pages of this web app: a settings tab that exists, not a page that was renamed or moved.
import { describe, expect, it } from 'vitest'
import desktopApp from '../../../desktop/ui/app.js?raw'
import settings from '../pages/Settings.tsx?raw'

const tabs = new Set([...settings.matchAll(/\['([a-z-]*)', '[A-Za-z]+'\]/g)].map(m => m[1]))

describe('paths the desktop app opens', () => {
  const paths = [...desktopApp.matchAll(/invoke\('open_docs', \{[^}]*path: '([^']+)'/g)].map(m => m[1])

  it('finds the buttons', () => {
    expect(paths).toContain('/settings/ocr-languages')
    expect(tabs.has('ocr-languages') && tabs.has('backup') && tabs.has('')).toBe(true)
  })

  it.each(paths)('%s is a settings tab of the web app', p => {
    const m = /^\/settings(?:\/([a-z-]+))?$/.exec(p)
    expect(m, p).not.toBeNull()
    expect(tabs.has(m![1] ?? '')).toBe(true)
  })
})
