import { describe, expect, it } from 'vitest'
import { pairingRequest, readRequest } from './pairing'

describe('the desktop app asks to connect (fourth review: the key in the fragment)', () => {
  const key = 'ab'.repeat(32)
  it('reads the fragment, never needing the query', () => {
    expect(pairingRequest(`#device_key=${key.toUpperCase()}&device_name=B%C3%BCro`, new URLSearchParams())).toEqual({ key, name: 'Büro' })
    expect(pairingRequest('', new URLSearchParams())).toBeNull()
    expect(pairingRequest('#other=1', new URLSearchParams())).toBeNull()
  })
  it('still understands an older app that used the query', () => {
    expect(pairingRequest('', new URLSearchParams(`device_key=${key}`))).toEqual({ key, name: 'Desktop' })
  })
})

describe('the desktop app asks to read the archive (drive)', () => {
  it('takes only a device id', () => {
    const id = '0f8fad5b-d9cb-469f-a165-70867728950e'
    expect(readRequest(`#device_read=${id.toUpperCase()}`)).toBe(id)
    expect(readRequest('#device_read=../x')).toBeNull()
    expect(readRequest('')).toBeNull()
  })
})
