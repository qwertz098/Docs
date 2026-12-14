import { readFileSync } from 'node:fs'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'
import { VitePWA } from 'vite-plugin-pwa'

const demo = process.env.VITE_DEMO === '1'
// What the phone's share menu offers to Docs: the file types the server stores (backend filecheck.share_accept(),
// a backend test keeps this file equal to it).
const shareAccept: string[] = JSON.parse(readFileSync(new URL('./share-accept.json', import.meta.url), 'utf8'))

export default defineConfig({
  base: demo ? './' : '/',
  build: {
    target: 'es2022', outDir: demo ? 'dist-demo' : 'dist', emptyOutDir: true,
    rollupOptions: demo ? undefined : { input: { main: 'index.html', intake: 'intake.html' } },
  },
  plugins: [
    react(),
    // the share handler (public/share-sw.js) checks shared files against the same list on the phone (fourth review)
    !demo && { name: 'share-accept', generateBundle() { this.emitFile({ type: 'asset', fileName: 'share-accept.json', source: JSON.stringify(shareAccept) }) } },
    !demo && VitePWA({
      registerType: 'autoUpdate',
      includeAssets: ['icon.svg'],
      manifest: {
        name: 'Docs', short_name: 'Docs', description: 'Documents, stack, tags, scan', lang: 'en',
        theme_color: '#1F6FD1', background_color: '#EEF1F5', display: 'standalone', start_url: '/',
        icons: [
          { src: '/icon-192.png', sizes: '192x192', type: 'image/png' },
          { src: '/icon-512.png', sizes: '512x512', type: 'image/png' },
          { src: '/icon.svg', sizes: 'any', type: 'image/svg+xml', purpose: 'any' },
        ],
        // Android's share menu (Chrome, Edge, Samsung Internet): the service worker (public/share-sw.js) takes the share
        // into the waiting queue on the phone; the server's /share is the fallback without it.
        share_target: { action: '/share', method: 'POST', enctype: 'multipart/form-data', params: { title: 'title', text: 'text', url: 'url', files: [{ name: 'files', accept: shareAccept }] } },
        // "Open with › Docs" in the file explorer (installed app in Chrome/Edge): the files land on the stack.
        file_handlers: [{ action: '/', accept: { 'application/pdf': ['.pdf'], 'image/jpeg': ['.jpg', '.jpeg'], 'image/png': ['.png'], 'image/tiff': ['.tif', '.tiff'], 'image/webp': ['.webp'] } }],
      },
      workbox: { importScripts: ['push-sw.js', 'share-sw.js'], navigateFallbackDenylist: [/^\/api/, /^\/mcp/, /^\/docs/, /^\/openapi/, /^\/health/, /^\/share/, /^\/act/, /^\/calendar/] },
    }),
  ],
  // the folder scripts (tools/docs-send.*) are bundled as raw text from the repository (lib/sendscript.ts)
  server: { fs: { allow: ['.', '../tools'] }, proxy: { '/api': 'http://127.0.0.1:8765', '/mcp': 'http://127.0.0.1:8765', '/docs': 'http://127.0.0.1:8765', '/openapi.json': 'http://127.0.0.1:8765' } },
})
