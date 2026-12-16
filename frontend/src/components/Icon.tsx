// Line symbols (24×24, stroke): the main menu's and those of a document's actions and status, one set so they match.
export const Icon = ({ d, size = 22 }: { d: string; size?: number }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={d} /></svg>
)

export const ICON = {
  stack: 'M4 7h16v13H4zM7 3h10', documents: 'M11 4a7 7 0 100 14 7 7 0 000-14zM20 20l-4-4', tasks: 'M4 7h16M4 12h16M4 17h10',
  objects: 'M3 11l9-7 9 7M5 9.5V20h14V9.5M10 20v-5h4v5', scan: 'M4 8V5h3M17 4h3v4M20 16v4h-3M7 20H4v-4M9 12a3 3 0 106 0 3 3 0 00-6 0',
  settings: 'M12 15a3 3 0 100-6 3 3 0 000 6zM19 12a7 7 0 00-.1-1l2-1.6-2-3.4-2.4 1a7 7 0 00-1.7-1L14.5 3h-5l-.3 2.5a7 7 0 00-1.7 1l-2.4-1-2 3.4 2 1.6a7 7 0 000 2l-2 1.6 2 3.4 2.4-1a7 7 0 001.7 1l.3 2.5h5l.3-2.5a7 7 0 001.7-1l2.4 1 2-3.4-2-1.6c.1-.3.1-.7.1-1z',
  help: 'M12 21a9 9 0 100-18 9 9 0 000 18zM9.5 9.5a2.5 2.5 0 115 .5c0 1.5-2.5 2-2.5 3.5M12 17h.01',
  info: 'M12 21a9 9 0 100-18 9 9 0 000 18zM12 11v6M12 7.5h.01', admin: 'M12 3l7 3v5c0 4.5-3 8-7 10-4-2-7-5.5-7-10V6zM9 12l2 2 4-4', collapse: 'M15 6l-6 6 6 6', expand: 'M9 6l6 6-6 6',
  upload: 'M12 16V4M7 9l5-5 5 5M4 20h16', shared: 'M4 13h4l2 3h4l2-3h4M4 13l2-8h12l2 8v6H4z', waiting: 'M12 21a9 9 0 100-18 9 9 0 000 18zM12 7v5l3 2',
  // a document: its status (stack, folder, trash can) and its actions
  folder: 'M3 7a2 2 0 012-2h4l2 2h8a2 2 0 012 2v8a2 2 0 01-2 2H5a2 2 0 01-2-2z',
  trash: 'M4 7h16M10 11v6M14 11v6M6 7l1 13h10l1-13M9 7V4h6v3',
  mail: 'M3 6h18v12H3zM3 7l9 6 9-6', download: 'M12 4v12M7 11l5 5 5-5M4 20h16', reply: 'M9 14L4 9l5-5M4 9h10a6 6 0 016 6v4',
  reread: 'M20 12a8 8 0 11-2.3-5.7M20 4v5h-5', pages: 'M8 3h11v14H8zM5 7v14h11', form: 'M4 20h4L19 9l-4-4L4 16zM13 7l4 4',
  split: 'M6 6a2 2 0 100 4 2 2 0 000-4zM6 14a2 2 0 100 4 2 2 0 000-4zM8 9l12 7M8 15l12-7', restore: 'M4 4v5h5M4.6 9A8 8 0 1112 20',
  file: 'M3 7a2 2 0 012-2h4l2 2h8a2 2 0 012 2v8a2 2 0 01-2 2H5a2 2 0 01-2-2zM9 13l2 2 4-4',
}
