// Help topics: one Markdown file per topic and language, src/help/<language>/<topic>.md. The first line "# Title" is
// the title. This list is the order of the table of contents; a topic missing in a language is shown in English.
//
// Markdown subset: "#"/"##"/"###" headings, blank line = paragraph, "- " list items, **bold**, *italic*, `code`,
// [text](/path) links inside the app, [text](https://…) links outside.
export const TOPICS = [
  'start', 'stack', 'scan', 'documents', 'filing', 'workflows', 'reminders', 'accounts', 'paper', 'mail', 'ai',
  'people', 'security', 'backup', 'import', 'install', 'languages',
] as const

export type Topic = { id: string; title: string; body: string; sections: { id: string; title: string }[] }

const files = import.meta.glob<string>('./*/*.md', { query: '?raw', import: 'default' })
const cache = new Map<string, Promise<Topic[]>>()

export function slug(text: string): string {
  return text.toLowerCase().normalize('NFKD').replace(/[̀-ͯ]/g, '').replace(/[^\p{L}\p{N}]+/gu, '-').replace(/^-|-$/g, '')
}

function parse(id: string, raw: string): Topic {
  const lines = raw.replace(/\r/g, '').split('\n')
  const title = lines[0].startsWith('# ') ? lines.shift()!.slice(2).trim() : id
  const body = lines.join('\n').trim()
  const sections = [...body.matchAll(/^## (.+)$/gm)].map(m => ({ id: slug(m[1]), title: m[1].trim() }))
  return { id, title, body, sections }
}

async function read(lang: string, id: string): Promise<Topic | null> {
  const f = files[`./${lang}/${id}.md`] ?? files[`./en/${id}.md`]
  return f ? parse(id, await f()) : null
}

/** All topics in a language (English where a translation is missing), in the order of TOPICS. */
export function topics(lang: string): Promise<Topic[]> {
  let p = cache.get(lang)
  if (!p) {
    p = Promise.all(TOPICS.map(id => read(lang, id))).then(list => list.filter((x): x is Topic => x !== null))
    cache.set(lang, p)
  }
  return p
}

/** Topic ids per language that exist as files (for the completeness check). */
export const FILES = Object.keys(files)
