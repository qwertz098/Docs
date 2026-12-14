import { beforeEach, describe, expect, it, vi } from 'vitest'

// Node has no Web Storage: a small one for both, before the module reads it
vi.hoisted(() => {
  const mk = () => { const m = new Map<string, string>(); return { getItem: (k: string) => m.get(k) ?? null, setItem: (k: string, v: string) => { m.set(k, String(v)) }, removeItem: (k: string) => { m.delete(k) }, clear: () => m.clear(), key: () => null, length: 0 } }
  Object.assign(globalThis, { sessionStorage: mk(), localStorage: mk() })
})
import { readOnlyIn, resetTargetSpace, setTargetSpace, targetSpace, targetSpaceName, writableSpaces } from './space'
import type { Space } from './session'

const sp = (id: string, kind: string, access: string, name = id): Space => ({ id, name, kind, access, members: [] })
const spaces = [sp('me', 'personal', 'owner'), sp('club', 'entity', 'write', 'Haushalt'), sp('anna', 'personal', 'read'), sp('in', 'inbox', 'write')]

describe('spaces in the web app (third review M4)', () => {
  beforeEach(() => resetTargetSpace())
  it('offers only spaces the person may write in, never the shared inbox', () => {
    expect(writableSpaces(spaces).map(s => s.id)).toEqual(['me', 'club'])
  })
  it('forgets a target space the person can no longer write in', () => {
    setTargetSpace('club')
    expect(targetSpace(spaces)).toBe('club')
    setTargetSpace('anna')
    expect(targetSpace(spaces)).toBeUndefined()
    setTargetSpace('')
    expect(targetSpace(spaces)).toBeUndefined()
  })
  it('knows read-only documents', () => {
    expect(readOnlyIn(spaces, 'anna')).toBe(true)
    expect(readOnlyIn(spaces, 'club')).toBe(false)
    expect(readOnlyIn(spaces, null)).toBe(false)
  })
})

describe('the upload target is never invisible (fourth review F1)', () => {
  beforeEach(() => resetTargetSpace())
  it('names the chosen space, nothing for the own one', () => {
    expect(targetSpaceName(spaces)).toBeNull()
    setTargetSpace('club')
    expect(targetSpaceName(spaces)).toBe('Haushalt')
    setTargetSpace('me')
    expect(targetSpaceName(spaces)).toBeNull()
  })
  it('lives only in this session and goes back to the own space on sign-out', () => {
    setTargetSpace('club')
    expect(sessionStorage.getItem('docs.target-space')).toBe('club')
    expect(localStorage.getItem('docs.target-space')).toBeNull()
    resetTargetSpace()
    expect(targetSpace(spaces)).toBeUndefined()
    expect(sessionStorage.getItem('docs.target-space')).toBeNull()
  })
})
