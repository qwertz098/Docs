import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'
import { VitePWA } from 'vite-plugin-pwa'

const demo = process.env.VITE_DEMO === '1'

export default defineConfig({
  base: demo ? './' : '/',
  build: {
    target: 'es2022', outDir: demo ? 'dist-demo' : 'dist', emptyOutDir: true,
    rollupOptions: demo ? undefined : { input: { main: 'index.html', intake: 'intake.html' } },
  },
  plugins: [
    react(),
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
        share_target: { action: '/share', method: 'POST', enctype: 'multipart/form-data', params: { title: 'title', files: [{ name: 'files', accept: ['application/pdf', 'image/*'] }] } },
        // "Open with › Docs" in the file explorer (installed app in Chrome/Edge): the files land on the stack.
        file_handlers: [{ action: '/', accept: { 'application/pdf': ['.pdf'], 'image/jpeg': ['.jpg', '.jpeg'], 'image/png': ['.png'], 'image/tiff': ['.tif', '.tiff'], 'image/webp': ['.webp'] } }],
      },
      workbox: { importScripts: ['push-sw.js'], navigateFallbackDenylist: [/^\/api/, /^\/mcp/, /^\/docs/, /^\/openapi/, /^\/health/, /^\/share/, /^\/act/, /^\/calendar/] },
    }),
  ],
  server: { proxy: { '/api': 'http://127.0.0.1:8765', '/mcp': 'http://127.0.0.1:8765', '/docs': 'http://127.0.0.1:8765', '/openapi.json': 'http://127.0.0.1:8765' } },
})
