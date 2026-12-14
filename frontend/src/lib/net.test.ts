import { describe, expect, it } from 'vitest'
import { isExternal } from './net'

// The same cases as the server's ai.is_external (S12): what the warning says is what the server does.
describe('isExternal', () => {
  it('treats the own network as internal', () => {
    for (const u of ['http://localhost:8080/v1', 'http://llm:8080', 'http://ollama:11434', 'http://127.0.0.1:1234', 'http://10.1.2.3',
      'http://192.168.178.20:8080', 'http://172.20.0.5', 'http://100.64.1.1', 'http://169.254.1.1', 'http://nas.local', 'http://box.lan',
      'http://docs.home.arpa', 'http://ai.internal', 'http://[::1]:8080', 'http://[fd00::5]', 'http://[fe80::1]', 'http://2130706433/'])
      expect(isExternal(u), u).toBe(false)
  })
  it('treats public names and addresses as external', () => {
    for (const u of ['https://api.anthropic.com', 'https://api.openai.com/v1', 'http://8.8.8.8', 'http://134744072/', 'https://example.org:8443',
      'http://[2606:4700::1111]'])
      expect(isExternal(u), u).toBe(true)
  })
  it('is not fooled by documentation ranges or garbage', () => {
    expect(isExternal('http://192.0.2.10')).toBe(false)
    expect(isExternal('not a url')).toBe(false)
  })
})
