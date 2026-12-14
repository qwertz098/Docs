import { describe, expect, it } from 'vitest'
import batText from '../../../tools/docs-send.bat?raw'
import { folderScript } from './sendscript'

const LINK = 'https://in.example.com/i/AbCdEfGhIjKlMnOpQrStUvWx'

describe('folder script', () => {
  it('fills the link into the Windows script and keeps CRLF only', () => {
    const bat = folderScript('bat', LINK)
    expect(bat).toContain(`\r\nset "DOCS_URL=${LINK}"\r\n`)
    expect(bat.replace(/\r\n/g, '')).not.toMatch(/[\r\n]/)
    expect(bat.match(/^set "DOCS_URL=/gm)).toHaveLength(1)
    // the same from a checkout with LF line ends
    const lf = batText.replace(/\r\n/g, '\n')
    expect(folderScript('bat', LINK, lf)).toBe(bat)
    expect(folderScript('bat', 'http://host:8091/i/a%b')).toContain('set "DOCS_URL=http://host:8091/i/a%%b"')
  })

  it('fills the link into the shell script with LF', () => {
    const sh = folderScript('sh', LINK)
    expect(sh).toContain(`\nDOCS_URL='${LINK}'\n`)
    expect(sh).not.toContain('\r')
    expect(sh.startsWith('#!/bin/sh\n')).toBe(true)
    expect(folderScript('sh', 'http://localhost:8080/i/$x$&')).toContain("DOCS_URL='http://localhost:8080/i/$x$&'")
  })

  it('refuses what is no plain link', () => {
    for (const bad of ['', 'ftp://x/i/a', 'https://x/i/a"b', "https://x/i/a'b", 'https://x/i/a b', 'https://x/i/a\nb'])
      expect(() => folderScript('sh', bad)).toThrow()
  })
})
