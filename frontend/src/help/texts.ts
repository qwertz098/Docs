// All help texts in one module, loaded only when the help is opened (one file instead of one per topic and language).
export default import.meta.glob<string>('./*/*.md', { query: '?raw', import: 'default', eager: true })
