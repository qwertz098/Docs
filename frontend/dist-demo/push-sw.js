// Web Push for reminders (imported into the generated service worker). Buttons open the confirmation page of the
// action link; nothing is changed by the notification itself.
self.addEventListener('push', event => {
  let data = { title: 'Docs', body: '', url: '/', actions: [] }
  try { data = { ...data, ...event.data.json() } } catch { /* plain text */ }
  event.waitUntil(self.registration.showNotification(data.title, {
    body: data.body, icon: '/icon-192.png', badge: '/icon-192.png', tag: data.url,
    data: { url: data.url, actions: Object.fromEntries((data.actions || []).map((a, i) => [`a${i}`, a.action])) },
    actions: (data.actions || []).map((a, i) => ({ action: `a${i}`, title: a.title })),
  }))
})

self.addEventListener('notificationclick', event => {
  event.notification.close()
  const d = event.notification.data || {}
  // only pages of this Docs (third review): a link to another origin opens the start page instead
  const wanted = (event.action && d.actions && d.actions[event.action]) || d.url || '/'
  let url = '/'
  try { const u = new URL(wanted, self.location.origin); if (u.origin === self.location.origin) url = u.href } catch { /* not a URL */ }
  event.waitUntil(self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then(list => {
    const same = list.find(c => c.url === url)
    return same ? same.focus() : self.clients.openWindow(url)
  }))
})
