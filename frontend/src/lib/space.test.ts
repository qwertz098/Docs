import { describe, expect, it } from 'vitest'
import { readOnlyIn, setTargetSpace, targetSpace, writableSpaces } from './space'
import type { Space } from './session'

const sp = (id: string, kind: string, access: string): Space => ({ id, name: id, kind, access, members: [] })
const spaces = [sp('me', 'personal', 'owner'), sp('club', 'entity', 'write'), sp('anna', 'personal', 'read'), sp('in', 'inbox', 'write')]

describe('spaces in the web app (third review M4)', () => {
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
