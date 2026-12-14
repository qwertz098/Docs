// Unit tests of the web app (`npm test`): plain functions and the HTTP client, in Node without a browser.
import { defineConfig } from 'vitest/config'

export default defineConfig({
  test: { include: ['src/**/*.test.ts'], environment: 'node' },
})
