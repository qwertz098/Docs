import { afterAll, beforeAll, describe, expect, it, vi } from 'vitest'
import { jobText, setLang } from '../i18n'

describe('jobText', () => {
  beforeAll(() => { vi.stubGlobal('document', { documentElement: {} }) })
  afterAll(async () => { await setLang('en'); vi.unstubAllGlobals() })
  it('shows a restore note in the chosen language by its code, the server text otherwise', async () => {
    await setLang('de')
    expect(jobText({ code: 'audit_kept', args: ['3'], text: 'audit_log: the 3 entries …' })).toMatch(/^Protokoll: Die 3 Einträge/)
    expect(jobText({ code: 'row_not_restored', args: ['tag', 't1', 'UNIQUE'], text: 'tag t1: not restored (UNIQUE)' })).toBe('tag t1: nicht wiederhergestellt (UNIQUE)')
    expect(jobText({ code: 'unknown_code', args: [], text: 'as written' })).toBe('as written')
    expect(jobText({ code: null, text: 'plain' })).toBe('plain')
  })
})
