// UI texts: English is the default, German the first translation and always complete (checked by `npm run check-i18n`).
import { useSyncExternalStore } from 'react'

export const en = {
  appName: 'Docs', stack: 'Stack', documents: 'Documents', folders: 'Folders', tasks: 'Tasks', ask: 'Ask', mail: 'Mail', scan: 'Scan',
  search: 'Search documents…', searchMode: 'Search', modeHybrid: 'Words and meaning', modeWords: 'Words', modeMeaning: 'Meaning',
  upload: 'Upload', dropHere: 'Drop files here to store them', uploading: 'Storing…', uploaded: '{0} stored', uploadErrors: 'Not stored',
  stackEmpty: 'The stack is empty. New documents land here first.', stackOf: '{0} of {1}', fileIt: 'File', fileWithSuggestions: 'Apply and file',
  later: 'Later', trash: 'Trash', toTrash: 'Move to trash', restore: 'Restore', suggestions: 'Suggestions', found: 'found in the text',
  check: 'please check', apply: 'Apply', applyAll: 'Apply all', title: 'Title', type: 'Type', correspondent: 'Correspondent', date: 'Date',
  amount: 'Amount', due: 'Due', asn: 'ASN', note: 'Note', fields: 'Own fields', tags: 'Tags', addTag: 'Add tag…', save: 'Save', saved: 'Saved',
  files: 'Files', original: 'Original', cameraImage: 'Camera image (original)', text: 'Text', textSource: 'Text from', history: 'History',
  open: 'Open', download: 'Download', reread: 'Read again', noText: 'No text yet.', all: 'All', inbox: 'On the stack', filed: 'Filed',
  newFolder: 'New folder', smartFolder: 'Smart folder from current search', name: 'Name', create: 'Create', export: 'Export ZIP',
  count: '{0} documents', smart: 'smart', addToFolder: 'Add to folder…', tasksEmpty: 'Nothing to do.', done: 'Done', proposals: 'Proposals from agents',
  accept: 'Confirm', reject: 'Reject', askPlaceholder: 'Ask your documents, e.g. “When does the car insurance end?”', askButton: 'Ask',
  noModel: 'No language model is set up; here are the matching documents.', sources: 'Sources', mailboxes: 'Mailboxes', newMailbox: 'New mailbox',
  host: 'Server', port: 'Port', security: 'Encryption', user: 'User name', password: 'Password', passwordKeep: 'leave empty to keep', folder: 'Folder',
  folderHint: 'Docs opens only this folder.', onlyKeyword: 'Only mails with keyword (optional)', interval: 'Every … minutes', readOnly: 'Read only (write nothing)',
  syncTags: 'Keywords ↔ tags', storeMail: 'Keep the mail itself', markFiled: 'Tag mails as filed', filedKeyword: 'Keyword for filed', enabled: 'Fetch automatically',
  test: 'Test', fetch: 'Fetch now', lastRun: 'Last run', erpMail: 'Docs is attached to an ERP; mail comes through the ERP.',
  scanTitle: 'Scan', takePhoto: 'Take photo', fromGallery: 'From gallery', pages: 'Pages', page: 'Page {0}', retake: 'Retake', remove: 'Remove',
  moveUp: 'Up', moveDown: 'Down', corners: 'Drag the corners onto the paper edges.', rotate: 'Rotate', colour: 'Colour', grey: 'Grey', bw: 'Black and white',
  useCorners: 'Straighten', keepMetadata: 'Keep metadata (time, device, GPS)', saveScan: 'Save as PDF', processing: 'Processing…',
  queued: 'No network: saved on the device, it goes up automatically.', queueWaiting: '{0} scan(s) waiting for the network', sent: 'Stored.',
  info: 'System', ocrEngine: 'Text recognition', llm: 'Language model', embeddings: 'Semantic search', on: 'on', off: 'off', api: 'API (Swagger)',
  undo: 'Undo', src_rule: 'by rule', src_rules: 'by rule', src_llm: 'by AI', src_ai: 'by AI', src_erp: 'from the ERP', src_mail: 'from mail', src_user: 'by you',
  st_todo: 'to do', st_done: 'done', st_important: 'important', st_paid: 'paid', st_tax: 'for tax', fromPool: 'from your tags', newTag: 'new tag', new: 'new',
  statusGroup: 'Status', labels: 'Tags', allFiled: 'All filed', allFiledHint: 'Nothing left on the stack.', keysHint: '→ file · ← later · ↑ trash · 1–9 take a suggestion',
  filedToast: 'Filed: {0}', laterToast: 'Later: {0}', trashToast: 'In the trash: {0}', welcome: 'Good to see you', dueSoon: 'Due soon', recent: 'Recently stored',
  home: 'Home', group: 'Group', matching: 'Matching', mNone: 'never', mAny: 'any word', mAll: 'all words', mExact: 'exact phrase', mRegex: 'regular expression', mAuto: 'learn automatically',
  manageTags: 'Tags', tagsHint: 'Tags are grouped (e.g. area: house, car, insurance). Matching decides when Docs suggests them; “learn automatically” learns from documents you tagged.',
  via_upload: 'Upload', via_capture: 'Scan', via_mail: 'Mail', via_import: 'Folder', via_api: 'API', invoiceNo: 'Invoice no.', sourcesNav: 'Sources', settings: 'Settings',
  editTags: 'Edit tags', views: 'Saved views', viewsHint: 'A view is a search plus tags. Documents are not put anywhere: each one is found under every tag it carries.', saveView: 'Save as view',
  autoDetect: 'Detect again', webcam: 'Webcam', scanDrop: 'Drop photos here, or use the camera or the file picker. Pages are straightened and cropped automatically; adjust the frame with ⌗.', adjustCorners: 'Adjust corners',
  kind: 'Kind', kindFolder: 'Folder (also a mounted network share)', kindWebdav: 'Cloud folder (WebDAV)', planned: 'planned', path: 'Path in the container', afterImport: 'After taking a file',
  afterMove: 'Move to Docs-abgelegt', afterDelete: 'Delete', afterKeep: 'Keep (remember)', recursive: 'Include sub-folders', subfolderTags: 'Sub-folder names become tags', folderSources: 'Folders', newSource: 'New folder source',
  folderSourcesHint: 'A scanner share (SMB/NFS mounted into the container, e.g. /consume) or a cloud folder over WebDAV (Nextcloud, NAS). New files land on the stack.',
  edit: 'Edit', m365Hint: 'Microsoft 365 (Outlook mail with categories, OneDrive/SharePoint) is planned over Microsoft Graph.', spaces: 'Spaces',
  spacesHint: 'Every person has a personal space; entities (household, company) have members. Each space can be shared to read or to write. Every document belongs to one space.',
  personal: 'personal', entity: 'entity', acc_owner: 'owner', acc_read: 'reads', acc_write: 'writes', acc_none: 'no access', share: 'Share', newEntity: 'New entity (e.g. household)',
  people: 'People', noPassword: 'no password', authHint: 'With DOCS_AUTH=local everyone signs in; without it Docs runs for one person without a password.', backups: 'Backups', backupNow: 'Back up now',
  backupHint: 'A backup is a plain folder: originals by space and year, index.html with search and tags, index.csv, docs.json, SPEC.md, checksums.', verify: 'Check', backupOk: 'Backup is intact.',
  singleUser: 'single user, no sign-in', signIn: 'Sign in', st_unpaid: 'unpaid', markPaid: 'Paid', paidToast: 'Marked paid',
  empty: 'Nothing here yet.', error: 'Error', back: 'Back', language: 'Language', quarantined: 'In quarantine', more: 'More',
  ai: "AI", aiChat: "Suggestions when filing", aiAsk: "Questions (Ask page)", aiOcrWeak: "Only pages Tesseract reads badly (saves the subscription)", aiOcrAlways: "Every page without a text layer", aiLikeChat: "like suggestions", aiOcr: "AI text recognition (scans)", aiEmbed: "Semantic search (embeddings)", aiReady: "ready", aiOff: "off", aiProvider: "Provider", aiAgent: "Agent (subscription)", aiNotInstalled: "not installed", aiInstalled: "installed", aiModel: "Model", aiKey: "API key", aiAgentDefault: "agent default", aiAgentMcp: "The agent may search and read Docs itself (MCP, as the asking person)", aiExternalOk: "I know that document contents (also names and addresses in them) go to this service outside our network.", aiBackToCompose: "Back to Compose", aiAgentHint: "Uses the subscription of a coding agent you sign in to (Claude Code, Codex, OpenCode) instead of an API key. Docs holds no key; the agent keeps its login in Docs' data folder and gets no shell and no files. Only for one person: a subscription is personal.", aiNoNode: "Node.js/npm is missing: use the image variant with the agent (Compose: DOCS_BUILD_TARGET=agent) or install Node.js.", aiUpdate: "Update", aiInstall: "Install", aiLogin: "Sign in", aiStatus: "Status", aiLogout: "Sign out", aiStop: "Stop", aiTermInput: "Input, e.g. the code from the login page", aiSend: "Send", aiHint: "Three jobs, each with its own service: local (Compose), Ollama, Claude, OpenAI, Mistral, Gemini, OpenRouter, your own, or a coding agent with your subscription. Settings here win over Compose; keys are stored encrypted.",
  general: "General", filing: "Filing", reminders: "Reminders", workflows: "Workflows", correspondents: "Correspondents", docTypes: "Document types", code: "Code", mergeInto: "Merge into…", confirmDelete: "Delete “{0}”? The documents stay.", confirmMerge: "Merge “{0}” into “{1}”? Its documents move there.", filingHint: "Tags, correspondents and document types. Matching decides what Docs suggests on its own: learned (auto), words or a regular expression.", editInSettings: "Edit in Settings › Filing", newCorrespondent: "New correspondent (e.g. HDI)", newDocType: "New document type (e.g. bank statement)", channelsHint: "Where your reminders reach you. Every person sets their own channels.", ch_mail: "E-mail", ch_push: "Push on this device", ch_telegram: "Telegram", ch_whatsapp: "WhatsApp", ch_ntfy: "ntfy", ch_webhook: "Webhook", minimal: "Short: no titles, amounts or names", externalHint: "Runs over external servers; short by default.", enablePush: "Enable push on this device", pushDenied: "The browser does not allow notifications here.", pushNeedsHttps: "Push needs HTTPS (or localhost) and the installed app.", calendar: "Phone calendar", calendarHint: "Subscribe to this address in the phone calendar (iPhone: Settings › Calendar › Accounts › Subscribed calendar; Android: via Google Calendar on the web or ICSx⁵). It shows due dates of open documents with an alarm. Keep it private: the address is the key.", copy: "Copy", copied: "Copied", notAvailable: "not set up on the server", address: "Address", chatId: "Chat ID", phone: "Phone number", url: "URL", addChannel: "Add", workflowsHint: "A workflow: when something happens, and conditions hold, then actions run. Buttons appear on every document their conditions fit.", when: "When", andIf: "and", then: "then", tr_added: "a document arrives", tr_filed: "a document is filed", tr_tagged: "a tag is set", tr_date: "a date comes near", tr_schedule: "on a rhythm", tr_button: "a button is pressed", every_daily: "daily", every_weekly: "weekly", every_monthly: "monthly", daysBefore: "days before", atHour: "from", hourSuffix: "o’clock", onDay: "on day", op_is: "is", op_is_not: "is not", op_has: "has", op_has_not: "has not", op_contains: "contains", op_gt: "greater than", op_lt: "less than", op_set: "is set", op_unset: "is empty", f_status: "Status", f_source: "Source", f_text: "Text", act_add_tags: "add tags", act_remove_tags: "remove tags", act_set_field: "set field", act_notify: "remind", act_log: "note in history", addCondition: "+ condition", addAction: "+ action", newWorkflow: "New workflow", message: "Message", allChannels: "all my channels", value: "Value", field: "Field", valueHint: "today, today+14, suggestion or a value", buttonLabel: "Button", everything: "every document",
}

export type Key = keyof typeof en

export const de: Record<Key, string> = {
  appName: 'Docs', stack: 'Stapel', documents: 'Dokumente', folders: 'Mappen', tasks: 'Aufgaben', ask: 'Fragen', mail: 'Mail', scan: 'Scannen',
  search: 'Dokumente durchsuchen…', searchMode: 'Suche', modeHybrid: 'Wörter und Bedeutung', modeWords: 'Wörter', modeMeaning: 'Bedeutung',
  upload: 'Hochladen', dropHere: 'Dateien hier ablegen', uploading: 'Wird abgelegt…', uploaded: '{0} abgelegt', uploadErrors: 'Nicht abgelegt',
  stackEmpty: 'Der Stapel ist leer. Neues landet zuerst hier.', stackOf: '{0} von {1}', fileIt: 'Ablegen', fileWithSuggestions: 'Übernehmen und ablegen',
  later: 'Später', trash: 'Papierkorb', toTrash: 'In den Papierkorb', restore: 'Wiederherstellen', suggestions: 'Vorschläge', found: 'im Text gefunden',
  check: 'bitte prüfen', apply: 'Übernehmen', applyAll: 'Alle übernehmen', title: 'Titel', type: 'Art', correspondent: 'Korrespondent', date: 'Datum',
  amount: 'Betrag', due: 'Fällig', asn: 'Archivnummer', note: 'Notiz', fields: 'Eigene Felder', tags: 'Schlagworte', addTag: 'Schlagwort…', save: 'Speichern', saved: 'Gespeichert',
  files: 'Dateien', original: 'Original', cameraImage: 'Kamerabild (Original)', text: 'Text', textSource: 'Text aus', history: 'Verlauf',
  open: 'Öffnen', download: 'Herunterladen', reread: 'Neu lesen', noText: 'Noch kein Text.', all: 'Alle', inbox: 'Auf dem Stapel', filed: 'Abgelegt',
  newFolder: 'Neue Mappe', smartFolder: 'Intelligente Mappe aus der Suche', name: 'Name', create: 'Anlegen', export: 'Als ZIP ausgeben',
  count: '{0} Dokumente', smart: 'intelligent', addToFolder: 'In Mappe…', tasksEmpty: 'Nichts zu erledigen.', done: 'Erledigt', proposals: 'Vorschläge von Agenten',
  accept: 'Bestätigen', reject: 'Ablehnen', askPlaceholder: 'Frag deine Dokumente, z. B. „Wann endet die Autoversicherung?“', askButton: 'Fragen',
  noModel: 'Es ist kein Sprachmodell eingerichtet; hier sind die passenden Dokumente.', sources: 'Quellen', mailboxes: 'Postfächer', newMailbox: 'Neues Postfach',
  host: 'Server', port: 'Port', security: 'Verschlüsselung', user: 'Benutzername', password: 'Passwort', passwordKeep: 'leer lassen = unverändert', folder: 'Ordner',
  folderHint: 'Docs öffnet nur diesen Ordner.', onlyKeyword: 'Nur Mails mit Schlüsselwort (optional)', interval: 'Alle … Minuten', readOnly: 'Nur lesen (nichts schreiben)',
  syncTags: 'Schlüsselwörter ↔ Schlagworte', storeMail: 'Die Mail selbst aufbewahren', markFiled: 'Mails als abgelegt markieren', filedKeyword: 'Schlüsselwort für abgelegt', enabled: 'Automatisch abholen',
  test: 'Testen', fetch: 'Jetzt abholen', lastRun: 'Letzter Lauf', erpMail: 'Docs hängt an einem ERP; Mails kommen über das ERP.',
  scanTitle: 'Scannen', takePhoto: 'Foto aufnehmen', fromGallery: 'Aus der Galerie', pages: 'Seiten', page: 'Seite {0}', retake: 'Neu aufnehmen', remove: 'Entfernen',
  moveUp: 'Hoch', moveDown: 'Runter', corners: 'Ecken auf die Papierkanten ziehen.', rotate: 'Drehen', colour: 'Farbe', grey: 'Graustufen', bw: 'Schwarzweiß',
  useCorners: 'Entzerren', keepMetadata: 'Metadaten behalten (Zeit, Gerät, GPS)', saveScan: 'Als PDF speichern', processing: 'Wird verarbeitet…',
  queued: 'Kein Netz: auf dem Gerät gespeichert, geht automatisch hoch.', queueWaiting: '{0} Scan(s) warten auf Netz', sent: 'Abgelegt.',
  info: 'System', ocrEngine: 'Texterkennung', llm: 'Sprachmodell', embeddings: 'Semantische Suche', on: 'an', off: 'aus', api: 'API (Swagger)',
  undo: 'Rückgängig', src_rule: 'nach Regel', src_rules: 'nach Regel', src_llm: 'von der KI', src_ai: 'von der KI', src_erp: 'aus dem ERP', src_mail: 'aus der Mail', src_user: 'von dir',
  st_todo: 'zu erledigen', st_done: 'erledigt', st_important: 'wichtig', st_paid: 'bezahlt', st_tax: 'zur Steuer', fromPool: 'aus deinen Schlagworten', newTag: 'neues Schlagwort', new: 'neu',
  statusGroup: 'Status', labels: 'Schlagworte', allFiled: 'Alles abgelegt', allFiledHint: 'Auf dem Stapel liegt nichts mehr.', keysHint: '→ ablegen · ← später · ↑ Papierkorb · 1–9 Vorschlag übernehmen',
  filedToast: 'Abgelegt: {0}', laterToast: 'Später: {0}', trashToast: 'Im Papierkorb: {0}', welcome: 'Schön, dass du da bist', dueSoon: 'Bald fällig', recent: 'Zuletzt abgelegt',
  home: 'Start', group: 'Gruppe', matching: 'Zuordnung', mNone: 'nie', mAny: 'eines der Wörter', mAll: 'alle Wörter', mExact: 'genauer Ausdruck', mRegex: 'regulärer Ausdruck', mAuto: 'automatisch lernen',
  manageTags: 'Schlagworte', tagsHint: 'Schlagworte haben Gruppen (z. B. Bereich: Haus, Auto, Versicherung). Die Zuordnung bestimmt, wann Docs sie vorschlägt; „automatisch lernen“ lernt aus den Dokumenten, die du schon verschlagwortet hast.',
  via_upload: 'Hochgeladen', via_capture: 'Scan', via_mail: 'Mail', via_import: 'Ordner', via_api: 'API', invoiceNo: 'Rechnungsnr.', sourcesNav: 'Quellen', settings: 'Einstellungen',
  editTags: 'Schlagworte bearbeiten', views: 'Gespeicherte Ansichten', viewsHint: 'Eine Ansicht ist eine Suche plus Schlagworte. Dokumente werden nirgends hineingelegt: jedes findet man unter allen seinen Schlagworten.', saveView: 'Als Ansicht speichern',
  autoDetect: 'Neu erkennen', webcam: 'Webcam', scanDrop: 'Fotos hier ablegen oder Kamera bzw. Dateiauswahl nutzen. Seiten werden automatisch entzerrt und zugeschnitten; den Rahmen mit ⌗ anpassen.', adjustCorners: 'Ecken anpassen',
  kind: 'Art', kindFolder: 'Ordner (auch eingebundene Netzwerkfreigabe)', kindWebdav: 'Cloud-Ordner (WebDAV)', planned: 'geplant', path: 'Pfad im Container', afterImport: 'Nach dem Abholen',
  afterMove: 'Nach Docs-abgelegt verschieben', afterDelete: 'Löschen', afterKeep: 'Liegen lassen (merken)', recursive: 'Unterordner einbeziehen', subfolderTags: 'Unterordnernamen werden Schlagworte', folderSources: 'Ordner', newSource: 'Neue Ordnerquelle',
  folderSourcesHint: 'Eine Scanner-Freigabe (SMB/NFS in den Container eingebunden, z. B. /consume) oder ein Cloud-Ordner über WebDAV (Nextcloud, NAS). Neue Dateien landen auf dem Stapel.',
  edit: 'Bearbeiten', m365Hint: 'Microsoft 365 (Outlook-Mail mit Kategorien, OneDrive/SharePoint) ist über Microsoft Graph geplant.', spaces: 'Bereiche',
  spacesHint: 'Jede Person hat einen persönlichen Bereich; Entitäten (Haushalt, Firma) haben Mitglieder. Jeder Bereich lässt sich zum Lesen oder Schreiben freigeben. Jedes Dokument gehört zu einem Bereich.',
  personal: 'persönlich', entity: 'Entität', acc_owner: 'Eigentümer', acc_read: 'liest', acc_write: 'schreibt', acc_none: 'kein Zugriff', share: 'Freigeben', newEntity: 'Neue Entität (z. B. Haushalt)',
  people: 'Personen', noPassword: 'kein Passwort', authHint: 'Mit DOCS_AUTH=local meldet sich jede Person an; ohne läuft Docs für eine Person ohne Passwort.', backups: 'Sicherungen', backupNow: 'Jetzt sichern',
  backupHint: 'Eine Sicherung ist ein gewöhnlicher Ordner: Originale nach Bereich und Jahr, index.html mit Suche und Schlagworten, index.csv, docs.json, SPEC.md, Prüfsummen.', verify: 'Prüfen', backupOk: 'Sicherung ist unversehrt.',
  singleUser: 'eine Person, ohne Anmeldung', signIn: 'Anmelden', st_unpaid: 'unbezahlt', markPaid: 'Bezahlt', paidToast: 'Als bezahlt markiert',
  empty: 'Hier ist noch nichts.', error: 'Fehler', back: 'Zurück', language: 'Sprache', quarantined: 'In Quarantäne', more: 'Mehr',
  ai: "KI", aiChat: "Vorschläge beim Ablegen", aiAsk: "Fragen (Seite Fragen)", aiOcrWeak: "Nur Seiten, die Tesseract schlecht liest (schont das Abo)", aiOcrAlways: "Jede Seite ohne Textebene", aiLikeChat: "wie Vorschläge", aiOcr: "KI-Texterkennung (Scans)", aiEmbed: "Semantische Suche (Embeddings)", aiReady: "bereit", aiOff: "aus", aiProvider: "Anbieter", aiAgent: "Agent (Abo)", aiNotInstalled: "nicht installiert", aiInstalled: "installiert", aiModel: "Modell", aiKey: "API-Schlüssel", aiAgentDefault: "Vorgabe des Agenten", aiAgentMcp: "Der Agent darf Docs selbst durchsuchen und lesen (MCP, als fragende Person)", aiExternalOk: "Mir ist klar, dass Dokumentinhalte (auch Namen und Adressen darin) an diesen Dienst außerhalb unseres Netzes gehen.", aiBackToCompose: "Zurück zu Compose", aiAgentHint: "Nutzt das Abo eines Coding-Agenten, bei dem du dich anmeldest (Claude Code, Codex, OpenCode), statt eines API-Schlüssels. Docs hält keinen Schlüssel; der Agent behält seine Anmeldung im Datenordner von Docs und bekommt keine Shell und keine Dateien. Nur für eine Person: ein Abo ist persönlich.", aiNoNode: "Node.js/npm fehlt: die Image-Variante mit Agent nehmen (Compose: DOCS_BUILD_TARGET=agent) oder Node.js installieren.", aiUpdate: "Aktualisieren", aiInstall: "Installieren", aiLogin: "Anmelden", aiStatus: "Status", aiLogout: "Abmelden", aiStop: "Abbrechen", aiTermInput: "Eingabe, z. B. der Code von der Anmeldeseite", aiSend: "Senden", aiHint: "Drei Aufgaben, jede mit eigenem Dienst: lokal (Compose), Ollama, Claude, OpenAI, Mistral, Gemini, OpenRouter, ein eigener oder ein Coding-Agent mit deinem Abo. Einstellungen hier gelten vor Compose; Schlüssel werden verschlüsselt gespeichert.",
  general: "Allgemein", filing: "Ablage", reminders: "Erinnerungen", workflows: "Abläufe", correspondents: "Kommunikationspartner", docTypes: "Dokumentarten", code: "Kürzel", mergeInto: "Zusammenführen mit…", confirmDelete: "„{0}“ löschen? Die Dokumente bleiben.", confirmMerge: "„{0}“ mit „{1}“ zusammenführen? Die Dokumente wandern dorthin.", filingHint: "Schlagworte, Kommunikationspartner und Dokumentarten. Die Zuordnung bestimmt, was Docs von selbst vorschlägt: gelernt (automatisch), Wörter oder ein regulärer Ausdruck.", editInSettings: "In Einstellungen › Ablage bearbeiten", newCorrespondent: "Neuer Kommunikationspartner (z. B. HDI)", newDocType: "Neue Dokumentart (z. B. Kontoauszug)", channelsHint: "Wo dich Erinnerungen erreichen. Jede Person stellt ihre eigenen Kanäle ein.", ch_mail: "E-Mail", ch_push: "Push auf dieses Gerät", ch_telegram: "Telegram", ch_whatsapp: "WhatsApp", ch_ntfy: "ntfy", ch_webhook: "Webhook", minimal: "Kurz: ohne Titel, Beträge und Namen", externalHint: "Läuft über fremde Server; deshalb ab Werk kurz.", enablePush: "Push auf diesem Gerät einschalten", pushDenied: "Der Browser erlaubt hier keine Benachrichtigungen.", pushNeedsHttps: "Push braucht HTTPS (oder localhost) und die installierte App.", calendar: "Telefon-Kalender", calendarHint: "Diese Adresse im Telefon-Kalender abonnieren (iPhone: Einstellungen › Kalender › Accounts › Kalenderabo; Android: über Google Kalender im Browser oder ICSx⁵). Er zeigt Fälligkeiten offener Dokumente mit Alarm. Nicht weitergeben: die Adresse ist der Schlüssel.", copy: "Kopieren", copied: "Kopiert", notAvailable: "auf dem Server nicht eingerichtet", address: "Adresse", chatId: "Chat-ID", phone: "Telefonnummer", url: "URL", addChannel: "Hinzufügen", workflowsHint: "Ein Ablauf: Wenn etwas passiert und die Bedingungen passen, dann laufen die Aktionen. Knöpfe erscheinen an jedem Dokument, auf das ihre Bedingungen passen.", when: "Wenn", andIf: "und", then: "dann", tr_added: "ein Dokument eingeht", tr_filed: "ein Dokument abgelegt wird", tr_tagged: "ein Schlagwort gesetzt wird", tr_date: "ein Datum näher rückt", tr_schedule: "im Rhythmus", tr_button: "ein Knopf gedrückt wird", every_daily: "täglich", every_weekly: "wöchentlich", every_monthly: "monatlich", daysBefore: "Tage vorher", atHour: "ab", hourSuffix: "Uhr", onDay: "am Tag", op_is: "ist", op_is_not: "ist nicht", op_has: "hat", op_has_not: "hat nicht", op_contains: "enthält", op_gt: "größer als", op_lt: "kleiner als", op_set: "ist gesetzt", op_unset: "ist leer", f_status: "Status", f_source: "Herkunft", f_text: "Text", act_add_tags: "Schlagworte setzen", act_remove_tags: "Schlagworte entfernen", act_set_field: "Feld setzen", act_notify: "erinnern", act_log: "ins Protokoll", addCondition: "+ Bedingung", addAction: "+ Aktion", newWorkflow: "Neuer Ablauf", message: "Nachricht", allChannels: "alle meine Kanäle", value: "Wert", field: "Feld", valueHint: "today, today+14, suggestion oder ein Wert", buttonLabel: "Knopf", everything: "jedes Dokument",
}

const dicts = { en, de }
type Lang = keyof typeof dicts
let lang: Lang = (() => {
  try {
    const stored = localStorage.getItem('docs.lang')
    if (stored === 'en' || stored === 'de') return stored
  } catch { /* storage blocked */ }
  return navigator.language.startsWith('de') ? 'de' : 'en'
})()
const listeners = new Set<() => void>()

export function setLang(l: Lang) {
  lang = l
  try { localStorage.setItem('docs.lang', l) } catch { /* ignore */ }
  document.documentElement.lang = l
  listeners.forEach(f => f())
}

export function getLang(): Lang { return lang }

export function t(key: Key, ...args: (string | number)[]): string {
  let s = (dicts[lang] as Record<string, string>)[key] ?? en[key]
  args.forEach((a, i) => { s = s.replace(`{${i}}`, String(a)) })
  return s
}

export function useLang(): Lang {
  return useSyncExternalStore(cb => { listeners.add(cb); return () => listeners.delete(cb) }, () => lang)
}
