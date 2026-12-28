// The app's own window: start assistant (two modes, a preset server of a rollout), profiles with their watched
// folders, scan, Docs on this computer (port, AI tools, OCR languages, move to a server), about (version, updates). Only this window may call the
// app's commands (capabilities/settings.json).
'use strict'

const invoke = (cmd, args) => window.__TAURI_INTERNALS__.invoke(cmd, args || {})
let TEXTS = {}
let lang = 'en'
let S = null // last state from the app
let section = (location.hash || '#profiles').slice(1)
let busy = false
let revealToken = false
let token = ''
let lastScan = ''
let serverForm = null // the start assistant's server form, while it is shown
let presetTried = false // the preset's profile is made by itself at most once per window
let draft = null // the watched folder being edited: {profile, folder: {...}}, kept across the redraws

function t(key, ...args) {
  const s = (TEXTS[lang] && TEXTS[lang][key]) || TEXTS.en[key] || key
  return s.replace(/\{(\d+)\}/g, (_, i) => String(args[Number(i)] ?? ''))
}

/** h('div', {class: 'x', onclick}, child, …): elements without innerHTML. */
function h(tag, attrs, ...kids) {
  const el = document.createElement(tag)
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === false || v == null) continue
    if (k.startsWith('on')) el.addEventListener(k.slice(2), v)
    else if (k === 'class') el.className = v
    else el.setAttribute(k, v === true ? '' : v)
  }
  for (const k of kids.flat()) if (k != null && k !== false) el.append(k.nodeType ? k : String(k))
  return el
}

function toast(text) {
  const el = document.getElementById('toast')
  el.textContent = text
  el.classList.add('show')
  clearTimeout(toast.timer)
  toast.timer = setTimeout(() => el.classList.remove('show'), 3500)
}

async function run(fn, ok) {
  if (busy) return
  busy = true
  if (document.activeElement && document.activeElement.blur) document.activeElement.blur()
  render()
  try {
    const r = await fn()
    const msg = typeof ok === 'function' ? ok(r) : ok
    if (msg) toast(msg)
    return r
  } catch (e) {
    toast(`${t('error')}: ${e}`)
  } finally {
    busy = false
    await refresh()
  }
}

// never put the copied text (a token) into a toast (fourth review)
function copy(text) {
  navigator.clipboard.writeText(text).then(() => toast(t('copied')), () => toast(t('copyFailed')))
}

async function refresh() {
  try { S = await invoke('state') } catch (e) { toast(String(e)) }
  render()
}

window.showSection = name => { location.hash = '#' + name }
window.addEventListener('hashchange', () => { section = location.hash.slice(1) || 'profiles'; render(true) })

// --- sections ------------------------------------------------------------------------------------------------------

function startView() {
  const P = S.preset // a preset server (--server, docs-desktop.json): the form is filled in
  const name = h('input', { type: 'text', class: 'wide', placeholder: t('fieldName'), 'aria-label': t('fieldName'), value: P ? P.label : null })
  const addr = h('input', { type: 'text', class: 'wide', placeholder: t('fieldAddress'), 'aria-label': t('fieldAddress'), value: P ? P.server : null })
  const lname = h('input', { type: 'text', class: 'wide', placeholder: t('fieldName'), 'aria-label': t('fieldName') })
  const hasLocal = S.profiles.some(p => p.mode === 'local')
  const localOffered = !P || P.local_allowed || hasLocal
  serverForm = h('form', { class: 'card', onsubmit: e => {
    e.preventDefault()
    run(async () => {
      let r
      try {
        r = await invoke('add_server_profile', { label: name.value, server: addr.value })
      } catch (e) {
        // plain http to a host on the internet: only after an explicit yes (fourth review D9)
        if (String(e) !== 'insecure_http' || !confirm(t('insecureAsk', addr.value.trim()))) throw e === 'insecure_http' ? t('insecureChip') : e
        r = await invoke('add_server_profile', { label: name.value, server: addr.value, confirmInsecure: true })
      }
      location.hash = '#profiles'
      return r
    }, r => r.paired ? t('saved') : t('pairingCode', r.code))
  } },
    h('h2', {}, t('modeServerTitle')), h('p', { class: 'small' }, t('modeServerText')),
    P ? h('p', { class: 'small' }, t('presetFrom', P.source)) : null,
    name, addr, h('div', { class: 'row' }, h('button', { class: 'primary', disabled: busy }, t('btnConnect'))))
  return [
    h('h1', {}, t('startTitle')),
    h('p', { class: 'muted' }, t('startIntro')),
    S.preset_warning ? h('div', { class: 'card warn' }, t('presetBroken', S.preset_warning)) : null,
    h('div', { class: 'modes' },
      serverForm,
      !localOffered ? h('p', { class: 'small muted' }, t('presetNoLocal')) : h('form', { class: 'card', onsubmit: e => {
        e.preventDefault()
        run(async () => { await invoke('add_local_profile', { label: lname.value }); location.hash = '#local' }, t('localStarting'))
      } },
        h('h2', {}, t('modeLocalTitle')), h('p', { class: 'small' }, t('modeLocalText')),
        hasLocal ? h('p', { class: 'small warn' }, t('localExists')) : !S.local.bundled ? h('p', { class: 'small warn' }, t('localMissing')) : lname,
        h('div', { class: 'row' }, h('button', { class: 'primary', disabled: busy || hasLocal || !S.local.bundled }, t('btnStartLocal'))))),
  ]
}

function statusLine(p) {
  const st = p.status || {}
  const state = !p.connected ? 'statusNotConnected' : st.state === 'offline' ? 'statusOffline' : st.state === 'not_connected' ? 'statusNotConnected'
    : st.state === 'starting' ? 'statusStarting' : 'statusOk'
  const bits = [t(state)]
  if (st.waiting) bits.push(t('waiting', st.waiting))
  if (st.sent) bits.push(t('sentCount', st.sent))
  if (st.refused) bits.push(t('refusedCount', st.refused))
  return h('div', { class: 'small ' + (state === 'statusOk' ? 'ok' : 'warn') }, bits.join(' · '),
    st.error ? h('div', { class: 'muted' }, st.error) : null,
    (st.skipped || []).length ? h('div', { class: 'warn' }, t('skipped', st.skipped.join(' · '))) : null)
}

function profileCard(p) {
  const active = S.active === p.id
  const who = p.mode === 'local' ? t('profileLocal') : `${p.server}${p.login ? ' · ' + t('connectedAs', p.login) : p.open ? ' · ' + t('noSignIn') : ''}`
  return h('div', { class: 'card' },
    h('div', { class: 'row' },
      h('b', { class: 'grow' }, p.label),
      h('span', { class: 'chip' }, p.mode === 'local' ? t('profileLocal') : t('profileServer')),
      p.insecure ? h('span', { class: 'chip warn' }, t('insecureChip')) : null,
      active ? h('span', { class: 'chip on' }, t('activeChip')) : h('button', { disabled: busy, onclick: () => run(() => invoke('set_active', { id: p.id })) }, t('btnUse'))),
    h('div', { class: 'small muted' }, who),
    p.min_version ? h('div', { class: 'small warn' }, t('serverMinVersion', p.min_version)) : null,
    statusLine(p),
    p.pairing ? h('div', { class: 'row' }, h('span', { class: 'small' }, t('pairingHint')), h('span', { class: 'code' }, p.pairing)) : null,
    h('div', { class: 'row' },
      h('b', { class: 'small grow' }, t('folders')),
      p.folders.length ? h('button', { disabled: busy, onclick: () => run(() => invoke('folder_check', { id: p.id }), t('folderChecking')) }, t('folderCheckNow')) : null,
      h('button', { disabled: busy, onclick: () => run(() => invoke('folder_add', { id: p.id }), f => f ? t('saved') : null) }, t('folderAdd'))),
    p.folders.length ? p.folders.map(f => folderRow(p, f)) : h('div', { class: 'small muted' }, t('folderNoneYet')),
    driveRow(p),
    h('div', { class: 'row' },
      h('button', { class: 'primary', disabled: busy, onclick: () => run(() => invoke('open_docs', { id: p.id })) }, t('btnOpenDocs')),
      p.mode === 'server' && !p.connected && !p.open ? h('button', { disabled: busy, onclick: () => run(() => invoke('connect', { id: p.id }), c => t('pairingCode', c)) }, t('btnConnectAgain')) : null,
      h('span', { class: 'grow' }),
      h('button', { disabled: busy, onclick: () => { if (confirm(t('removeAsk', p.label))) run(() => invoke('remove_profile', { id: p.id })) } }, t('btnRemove'))))
}

const when = secs => secs ? new Date(secs * 1000).toLocaleString(lang, { dateStyle: 'short', timeStyle: 'short' }) : ''
const lines = text => text.split('\n').map(s => s.trim()).filter(Boolean)

/** One watched folder: where, what happens to its files, its last activity; its settings when opened. */
function folderRow(p, f) {
  const st = ((p.status || {}).folders || {})[f.id] || {}
  const editing = draft && draft.profile === p.id && draft.folder.id === f.id
  const bits = []
  if (st.checked) bits.push(t('folderLastCheck', when(st.checked)))
  if (st.waiting) bits.push(t('waiting', st.waiting))
  if (st.sent) bits.push(t('sentCount', st.sent))
  if (st.known) bits.push(t('folderKnown', st.known))
  const extra = [...f.tags, f.correspondent, f.doctype].filter(Boolean)
  return h('div', { class: 'folder' },
    h('div', { class: 'row' },
      h('code', { class: 'grow' }, f.path),
      h('span', { class: 'chip' }, t({ keep: 'afterKeep', move: 'afterMove', delete: 'afterDelete' }[f.after])),
      f.enabled ? null : h('span', { class: 'chip warn' }, t('folderOff')),
      h('button', { onclick: () => run(() => invoke('folder_open', { id: p.id, folder: f.id })) }, t('btnOpen')),
      h('button', { disabled: busy, onclick: () => { draft = editing ? null : { profile: p.id, folder: structuredClone(f) }; render(true) } }, editing ? t('btnClose') : t('folderEdit')),
      h('button', { disabled: busy, onclick: () => { if (confirm(t('folderRemoveAsk', f.path))) run(() => invoke('folder_remove', { id: p.id, folder: f.id })) } }, t('btnRemove'))),
    extra.length ? h('div', { class: 'small muted' }, extra.join(' · ')) : null,
    bits.length ? h('div', { class: 'small muted' }, bits.join(' · ')) : null,
    st.last ? h('div', { class: 'small muted' }, t('folderLast', st.last, when(st.last_at))) : null,
    st.error ? h('div', { class: 'small warn' }, st.error) : null,
    editing ? folderForm(p, draft.folder) : null)
}

function folderForm(p, d) {
  const text = (key, label, attrs) => h('label', { class: 'field' }, h('span', { class: 'small' }, label),
    h('input', { type: 'text', value: d[key], oninput: e => { d[key] = e.target.value }, ...attrs }))
  const shown = (key, sep) => Array.isArray(d[key]) ? d[key].join(sep) : d[key]
  const list = (key, label, sep) => h('label', { class: 'field' }, h('span', { class: 'small' }, label), sep === ','
    ? h('input', { type: 'text', value: shown(key, ', '), oninput: e => { d[key] = e.target.value } })
    : h('textarea', { rows: 4, oninput: e => { d[key] = e.target.value } }, shown(key, '\n')))
  const after = h('select', { 'aria-label': t('folderAfter'), onchange: e => { d.after = e.target.value; render(true) } },
    ...['keep', 'move', 'delete'].map(k => h('option', { value: k, selected: d.after === k }, t({ keep: 'afterKeep', move: 'afterMove', delete: 'afterDelete' }[k]))))
  const save = () => run(async () => {
    const asList = (v, sep) => Array.isArray(v) ? v : sep === ',' ? v.split(',').map(s => s.trim()).filter(Boolean) : lines(v)
    const folder = { ...d, tags: asList(d.tags, ','), fields: asList(d.fields, '\n'), exclude: asList(d.exclude, '\n') }
    await invoke('folder_save', { id: p.id, folder })
    draft = null
  }, t('saved'))
  return h('div', { class: 'card inner' },
    h('label', { class: 'check' }, h('input', { type: 'checkbox', checked: d.enabled, onchange: e => { d.enabled = e.target.checked } }), t('folderEnabled')),
    list('tags', t('folderTags'), ','),
    h('div', { class: 'row' }, text('correspondent', t('folderCorrespondent')), text('doctype', t('folderDoctype'))),
    list('fields', t('folderFields'), '\n'),
    text('levels', t('folderLevels'), { placeholder: 'korrespondent,feld:Jahr' }),
    h('div', { class: 'small muted' }, t('folderLevelsHint')),
    list('exclude', t('folderExclude'), '\n'),
    h('div', { class: 'small muted' }, t('folderExcludeHint')),
    h('div', { class: 'row' }, h('span', { class: 'small' }, t('folderAfter')), after,
      d.after === 'move' ? text('sent_dir', t('folderSentDir')) : null),
    h('div', { class: 'small muted' }, d.after === 'keep' ? t('afterKeepHint') : d.after === 'move' ? t('afterMoveHint', d.sent_dir) : t('afterDeleteHint')),
    h('div', { class: 'row' },
      h('button', { class: 'primary', disabled: busy, onclick: save }, t('btnSave')),
      h('button', { onclick: () => { draft = null; render(true) } }, t('btnCancel'))))
}

/** "Archive as a drive" of a profile (drive_app.rs): on/off, where, name, how often; the state of the mount. */
function driveRow(p) {
  const d = p.drive
  if (!d) return null
  const st = d.status || { state: 'off' }
  const line = st.state === 'mounted' ? h('span', { class: 'ok' }, t('driveMounted', st.path))
    : st.state === 'starting' ? h('span', { class: 'muted' }, t('driveStarting'))
    : st.state === 'needs_read' ? h('span', { class: 'warn' }, t('driveNeedsRead'))
    : st.state === 'not_connected' ? h('span', { class: 'warn' }, t('driveNotConnected'))
    : st.state === 'unsupported' ? h('span', { class: 'warn' }, t('driveUnsupported'))
    : st.state === 'error' ? h('span', { class: 'warn' }, t('driveError', st.message)) : null
  const label = h('input', { type: 'text', value: d.label, 'aria-label': t('driveLabelField'), size: 18 })
  const every = h('input', { type: 'number', min: 5, max: 3600, value: d.refresh_secs, 'aria-label': t('driveRefresh'), style: 'width:5em' })
  const apply = () => run(() => invoke('set_drive', { id: p.id, enabled: d.enabled, mount: null, label: label.value, refreshSecs: Number(every.value) || 30 }))
  return h('div', { class: 'drive' },
    h('label', { class: 'check' }, h('input', { type: 'checkbox', checked: d.enabled, disabled: busy || !d.supported,
      onchange: e => run(() => invoke('set_drive', { id: p.id, enabled: e.target.checked, mount: null, label: null, refreshSecs: null })) }), h('b', {}, t('driveOn'))),
    h('div', { class: 'small muted' }, d.supported ? t('driveHint', t('driveInbox')) : t('driveUnsupported')),
    d.enabled ? h('div', { class: 'row small' }, h('span', { class: 'grow' }, line),
      st.state === 'needs_read' ? h('button', { class: 'primary', disabled: busy, onclick: () => run(() => invoke('drive_allow_read', { id: p.id })) }, t('driveAllowRead')) : null,
      st.state === 'mounted' ? h('button', { onclick: () => run(() => invoke('drive_open', { id: p.id })) }, t('driveOpen')) : null) : null,
    d.enabled ? h('div', { class: 'row small' },
      h('span', { class: 'grow' }, t('driveWhere'), ': ', h('code', {}, d.mount)),
      h('button', { disabled: busy, onclick: () => run(() => invoke('drive_pick_mount', { id: p.id })) }, t('btnChange'))) : null,
    d.enabled ? h('div', { class: 'row small' }, t('driveLabelField'), label, t('driveRefresh'), every,
      h('button', { disabled: busy, onclick: apply }, t('driveApply'))) : null)
}

function profilesView() {
  if (!S.profiles.length) return [S.config_warning ? h('div', { class: 'card warn' }, t('configBroken', S.config_warning)) : null, ...startView()]
  return [
    h('div', { class: 'row' }, h('h1', { class: 'grow' }, t('navProfiles')), h('button', { onclick: () => { location.hash = '#start' } }, t('btnAddProfile'))),
    S.config_warning ? h('div', { class: 'card warn' }, t('configBroken', S.config_warning)) : null,
    ...S.profiles.map(profileCard),
    S.profiles.length > 1 ? h('div', { class: 'small muted' }, S.shared_web_store ? t('sharedWebStore') : t('profilesNoBoundary')) : null,
    S.revoke_waiting ? h('div', { class: 'small warn' }, t('revokeWaiting', S.revoke_waiting)) : null,
    h('div', { class: 'card' },
      h('label', { class: 'check' }, h('input', { type: 'checkbox', checked: S.paused, onchange: e => run(() => invoke('set_paused', { paused: e.target.checked })) }), t('pauseAll')),
      h('label', { class: 'check' }, h('input', { type: 'checkbox', checked: S.autostart, onchange: e => run(() => invoke('set_autostart', { on: e.target.checked })) }), t('autostart')),
      h('div', { class: 'row' }, h('button', { disabled: busy, onclick: () => run(() => invoke('queue_send'), n => t('tipQueued', n)) }, t('btnSendFiles')),
        h('span', { class: 'small muted' }, t('sendFilesHint'))),
      S.token_store === 'file' ? h('div', { class: 'small warn' }, t('tokensFile')) : null),
  ]
}

function scanView() {
  const active = S.profiles.find(p => p.id === S.active)
  const title = h('input', { type: 'text', class: 'wide', placeholder: t('fieldTitle'), 'aria-label': t('fieldTitle') })
  if (!S.profiles.length) return startView()
  return [
    h('h1', {}, t('scanTitle')),
    h('div', { class: 'card' },
      h('p', { class: 'small' }, S.scan === 'wia' ? t('scanWia') : S.scan === 'scanimage' ? t('scanSane') : t('scanNone')),
      h('div', { class: 'small muted' }, t('scanFor', active ? active.label : '–')),
      S.scan !== 'none' ? h('div', { class: 'row' },
        h('button', { class: S.scan_pages ? '' : 'primary', disabled: busy, onclick: () => run(() => invoke('scan_page')) }, S.scan_pages ? t('btnScanMore') : t('btnScanPage')),
        h('span', { class: 'small' }, t('pages', S.scan_pages))) : null,
      S.scan_pages ? h('div', { class: 'row' }, title,
        h('button', { class: 'primary', disabled: busy, onclick: () => run(async () => { lastScan = await invoke('scan_send', { title: title.value }); return lastScan }, f => t('scanSent', f)) }, t('btnSendPdf')),
        h('button', { disabled: busy, onclick: () => run(() => invoke('scan_discard')) }, t('btnDiscard'))) : null),
  ]
}

function snippet(label, text) {
  return h('div', {}, h('div', { class: 'row' }, h('b', { class: 'small grow' }, label), h('button', { onclick: () => copy(text) }, t('btnCopy'))), h('pre', {}, text))
}

function localView() {
  const L = S.local
  const local = S.profiles.find(p => p.mode === 'local')
  if (!local) return startView()
  const srv = L.server || { state: 'stopped' }
  const state = srv.state === 'running' ? h('span', { class: 'ok' }, t('localRunning', srv.url))
    : srv.state === 'starting' ? h('span', {}, t('localStarting'))
      : srv.state === 'port_taken' ? h('span', { class: 'warn' }, t('localPortTaken', srv.port))
        : srv.state === 'missing' ? h('span', { class: 'warn' }, t('localMissing'))
          : srv.state === 'failed' ? h('span', { class: 'warn' }, t('localFailed', srv.error)) : h('span', {}, t('localStopped'))
  const port = h('input', { type: 'number', min: '1024', max: '65535', value: L.port ?? '', 'aria-label': t('portLabel'), style: 'width:110px' })
  const setPort = n => { if (confirm(t('portAsk', n))) run(() => invoke('local_set_port', { port: Number(n) })) }
  const mcp = L.mcp || ''
  const shown = revealToken && token ? token : '••••••••••••••••'
  const tok = revealToken && token ? token : '<TOKEN>'
  return [
    h('h1', {}, t('localTitle')),
    h('div', { class: 'card' },
      h('div', { class: 'row' }, h('span', { class: 'grow' }, state),
        srv.state === 'port_taken' && srv.free ? h('button', { class: 'primary', disabled: busy, onclick: () => setPort(srv.free) }, t('localUseFree', srv.free)) : null,
        h('button', { disabled: busy, onclick: () => run(() => invoke('local_restart')) }, t('btnRestart')),
        h('button', { onclick: () => run(() => invoke('open_path', { what: 'logs' })) }, t('btnLogs'))),
      h('div', { class: 'row' }, h('label', { class: 'row small' }, t('portLabel'), port),
        h('button', { disabled: busy, onclick: () => { const n = Number(port.value); if (n < 1024 || n > 65535) toast(t('portInvalid')); else setPort(n) } }, t('btnApply'))),
      h('div', { class: 'small muted' }, t('portHint')),
      srv.state === 'running' ? h('div', { class: 'small muted' }, t(L.render ? 'renderOn' : 'renderOff')) : null),
    h('div', { class: 'card' },
      h('h2', {}, t('aiTitle')),
      h('div', { class: 'small' }, t('aiHint')),
      h('div', { class: 'row' }, h('b', { class: 'small' }, t('mcpAddress')), h('code', { class: 'grow' }, mcp), h('button', { onclick: () => copy(mcp) }, t('btnCopy'))),
      h('div', { class: 'row' }, h('b', { class: 'small' }, t('token')), h('code', { class: 'grow' }, shown),
        h('button', { onclick: async () => { token = await invoke('local_ai_token'); revealToken = !revealToken; render() } }, t('btnShow')),
        h('button', { onclick: async () => copy(await invoke('local_ai_token')) }, t('btnCopy'))),
      snippet(t('snippetClaudeCode'), `claude mcp add --transport http docs ${mcp} --header "Authorization: Bearer ${tok}"`),
      snippet(t('snippetClaudeDesktop'), JSON.stringify({ mcpServers: { docs: { command: 'npx', args: ['-y', 'mcp-remote', mcp, '--header', 'Authorization:${AUTH}'], env: { AUTH: `Bearer ${tok}` } } } }, null, 2)),
      snippet(t('snippetGeneric'), `URL: ${mcp}\nHeader: Authorization: Bearer ${tok}`),
      h('div', { class: 'row' }, h('button', { disabled: busy, onclick: () => { if (confirm(t('renewAsk'))) run(async () => { await invoke('local_renew_ai_token'); token = ''; revealToken = false }) } }, t('btnRenew')))),
    h('div', { class: 'card' },
      h('h2', {}, t('ocrTitle')), h('div', { class: 'small' }, t('ocrHint')),
      h('div', { class: 'row' }, h('button', { disabled: busy || srv.state !== 'running', onclick: () => run(() => invoke('open_docs', { id: local.id, path: '/admin/ocr-languages' })) }, t('btnOpenOcr')))),
    h('div', { class: 'card' },
      h('h2', {}, t('moveTitle')), h('div', { class: 'small' }, t('moveSteps')),
      h('div', { class: 'row' },
        h('button', { disabled: busy || srv.state !== 'running', onclick: () => run(() => invoke('open_docs', { id: local.id, path: '/admin/backup' })) }, t('btnOpenBackup')),
        h('button', { onclick: () => run(() => invoke('open_path', { what: 'backups' })) }, t('btnBackupFolder')))),
  ]
}

// --- updates (update.rs) -------------------------------------------------------------------------------------------

function installUpdate() {
  const v = S.update.status.available
  if (confirm(t('updateInstallAsk', v))) run(() => invoke('update_install'))
}

/** The card above every section when a newer version is published or a Docs server expects one. */
function updateCard() {
  const U = S.update
  const st = U.status
  const min = S.profiles.find(p => p.min_version)
  if (!st.available && !min && !st.installing) return null
  const v = st.available
  const pct = st.total ? `${Math.min(100, Math.round(st.done / st.total * 100))} %` : st.done ? `${Math.round(st.done / 1048576)} MB` : ''
  return h('div', { class: 'card update' },
    h('b', {}, v ? (U.can_install ? t('updateAvailable', v) : t('updateNewVersion', v)) : t('serverMinVersion', min.min_version)),
    v && min ? h('div', { class: 'small warn' }, `${min.label}: ${t('serverMinVersion', min.min_version)}`) : null,
    st.installing ? h('div', { class: 'small' }, t('updateInstalling', pct))
      : h('div', { class: 'small muted' }, U.can_install ? t('updateInstallHint') : S.os === 'linux' ? t('updateLinuxHint') : t('updateManualHint')),
    h('div', { class: 'row' },
      U.can_install && v ? h('button', { class: 'primary', disabled: busy || st.installing, onclick: installUpdate }, t('updateInstall')) : null,
      !v ? h('button', { disabled: busy || st.checking, onclick: () => run(() => invoke('update_check_now')) }, t('updateCheckNow')) : null,
      h('button', { onclick: () => run(() => invoke('open_release')) }, t('updateReleasePage'))))
}

function updateLine() {
  const st = S.update.status
  if (st.checking) return h('span', {}, t('updateChecking'))
  if (st.error) return h('span', { class: 'warn' }, t('updateFailed', st.error))
  if (st.available) return h('span', { class: 'ok' }, S.update.can_install ? t('updateAvailable', st.available) : t('updateNewVersion', st.available))
  if (st.checked) return h('span', {}, t('updateUpToDate', new Date(st.checked * 1000).toLocaleString(lang)))
  return h('span', { class: 'muted' }, t('updateNotYet'))
}

function aboutView() {
  const names = { en: 'English', de: 'Deutsch', fr: 'Français', es: 'Español', it: 'Italiano', zh: '中文', ja: '日本語' }
  const sel = h('select', { 'aria-label': t('language'), onchange: e => { try { localStorage.setItem('lang-picked', '1') } catch { /* private mode */ } run(() => invoke('set_lang', { lang: e.target.value })) } },
    ...Object.entries(names).map(([k, v]) => h('option', { value: k, selected: k === lang }, v)))
  return [
    h('h1', {}, t('aboutTitle')),
    h('div', { class: 'card' },
      h('div', {}, t('aboutVersion', S.version)),
      h('label', { class: 'check' }, h('input', { type: 'checkbox', checked: S.update.check, onchange: e => run(() => invoke('set_update_check', { on: e.target.checked })) }), t('updateCheck')),
      h('div', { class: 'small muted' }, t('updateCheckHint')),
      h('div', { class: 'row small' }, h('span', { class: 'grow' }, updateLine()),
        h('button', { disabled: busy || S.update.status.checking || S.update.status.installing, onclick: () => run(() => invoke('update_check_now')) }, t('updateCheckNow'))),
      h('label', { class: 'row small' }, t('language'), sel),
      h('div', { class: 'small muted' }, t('help')),
      h('div', { class: 'small muted' }, t('licences'))),
  ]
}

function render(force) {
  if (!S) return
  lang = TEXTS[S.lang] ? S.lang : 'en'
  document.documentElement.lang = lang
  for (const a of document.querySelectorAll('[data-t]')) a.textContent = t(a.dataset.t)
  for (const a of document.querySelectorAll('#nav a')) a.classList.toggle('on', a.getAttribute('href') === '#' + section)
  // a rollout that keeps everything on its server does not offer "Only this computer" (preset.rs)
  document.getElementById('nav-local').hidden = !!(S.preset && !S.preset.local_allowed) && !S.profiles.some(p => p.mode === 'local')
  const view = { start: startView, profiles: profilesView, scan: scanView, local: localView, about: aboutView }[section] || profilesView
  const main = document.getElementById('main')
  const focus = document.activeElement && ['INPUT', 'TEXTAREA', 'SELECT'].includes(document.activeElement.tagName) && main.contains(document.activeElement)
  if (focus && !force) return // do not take away what someone is typing; the next refresh draws it
  serverForm = null
  main.replaceChildren(...[updateCard(), ...view()].filter(x => x != null && x !== false)) // null would show as text
  // the first start of a rollout: make the preset's profile and go straight to the pairing code – through the same
  // form, so a plain-http address on the internet asks first
  if (serverForm && S.preset && S.preset.auto && !presetTried && !busy) {
    presetTried = true
    serverForm.requestSubmit()
  }
}

async function boot() {
  TEXTS = await (await fetch('i18n.json')).json()
  let picked = false
  try { picked = !!localStorage.getItem('lang-picked') } catch { /* private mode */ }
  if (!picked) await invoke('set_lang', { lang: (navigator.language || 'en').slice(0, 2) }).catch(() => undefined)
  await refresh()
  setInterval(refresh, 2000)
}

boot()
