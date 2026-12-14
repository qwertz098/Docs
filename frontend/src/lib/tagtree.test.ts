import { describe, expect, it, vi } from 'vitest'

// Node has no working Web Storage: a small one, before the module reads it
vi.hoisted(() => {
  const m = new Map<string, string>()
  Object.assign(globalThis, { localStorage: { getItem: (k: string) => m.get(k) ?? null, setItem: (k: string, v: string) => { m.set(k, String(v)) }, removeItem: (k: string) => { m.delete(k) } } })
})
import type { Tag } from '../api'
import { groupTree, height, loadCollapsed, openRows, parentChoices, pathOfName, saveCollapsed, tagPath, tagTree } from './tagtree'

const tag = (id: string, name: string, parent_id: string | null = null, extra: Partial<Tag> = {}): Tag =>
  ({ id, name, kind: 'label', color: '#000', parent_id, group: null, ...extra })
// invented: Haus › Strom › Zähler, Haus › Wasser, Auto, and a status tag
const TAGS = [tag('todo', 'todo', null, { kind: 'status' }), tag('h', 'Haus', null, { group: 'Bereich' }), tag('a', 'Auto', null, { group: 'Bereich' }),
  tag('s', 'Strom', 'h'), tag('w', 'Wasser', 'h', { group: 'Andere' }), tag('z', 'Zähler', 's')]

describe('tag tree', () => {
  it('puts each tag under its parent, in the order of the list, with its depth', () => {
    const rows = tagTree(TAGS)
    expect(rows.map(r => `${'-'.repeat(r.depth)}${r.tag.name}`)).toEqual(['todo', 'Haus', '-Strom', '--Zähler', '-Wasser', 'Auto'])
    expect(rows.find(r => r.tag.id === 'z')!.ancestors).toEqual(['h', 's'])
    expect(rows.find(r => r.tag.id === 'h')!.children).toBe(2)
  })
  it('moves the tags below a hidden (deleted) tag up to the next one above', () => {
    expect(tagTree(TAGS, new Set(['s'])).map(r => `${'-'.repeat(r.depth)}${r.tag.name}`)).toEqual(['todo', 'Haus', '-Wasser', '-Zähler', 'Auto'])
    expect(tagTree(TAGS, new Set(['h'])).map(r => `${'-'.repeat(r.depth)}${r.tag.name}`)).toEqual(['todo', 'Auto', 'Strom', '-Zähler', 'Wasser'])
  })
  it('survives a circle and a missing parent', () => {
    const odd = [tag('x', 'X', 'y'), tag('y', 'Y', 'x'), tag('o', 'Orphan', 'gone'), tag('self', 'Self', 'self')]
    const rows = tagTree(odd)
    expect(rows.map(r => r.tag.id).sort()).toEqual(['o', 'self', 'x', 'y'])
    expect(rows.find(r => r.tag.id === 'o')!.depth).toBe(0)
    expect(tagPath(odd[0], odd)).toBe('Y › X')
    expect(height('x', odd)).toBe(2)
  })
  it('groups by the group of the top tag', () => {
    expect(groupTree(tagTree(TAGS)).map(([g, rows]) => [g, rows.map(r => r.tag.name)])).toEqual([
      ['Status', ['todo']], ['Bereich', ['Haus', 'Strom', 'Zähler', 'Wasser', 'Auto']]])
  })
  it('writes paths and knows which tags may become a parent', () => {
    expect(tagPath(TAGS[5], TAGS)).toBe('Haus › Strom › Zähler')
    expect(pathOfName('zähler', TAGS)).toBe('Haus › Strom › Zähler')
    expect(pathOfName('neu', TAGS)).toBe('neu')
    expect(parentChoices(TAGS[1], TAGS).map(x => x.name)).toEqual(['Auto'])  // not itself, not below it, no status tag
    expect(parentChoices(TAGS[0], TAGS)).toEqual([])
    expect(parentChoices(null, TAGS).map(x => x.name)).toEqual(['Haus', 'Auto', 'Strom', 'Wasser', 'Zähler'])
    const deep = [tag('1', 'L1'), tag('2', 'L2', '1'), tag('3', 'L3', '2'), tag('4', 'L4', '3'), tag('5', 'L5', '4'), tag('n', 'New'), tag('p', 'Pair'), tag('c', 'Child', 'p')]
    expect(parentChoices(deep[5], deep).map(x => x.name)).not.toContain('L5')  // a sixth level
    expect(parentChoices(deep[5], deep).map(x => x.name)).toContain('L4')
    expect(parentChoices(deep[6], deep).map(x => x.name)).not.toContain('L4')  // Pair › Child would end on level 6
  })
  it('hides the rows of collapsed branches and remembers them per browser', () => {
    expect(openRows(tagTree(TAGS), new Set(['s'])).map(r => r.tag.name)).toEqual(['todo', 'Haus', 'Strom', 'Wasser', 'Auto'])
    expect(openRows(tagTree(TAGS), new Set(['h'])).map(r => r.tag.name)).toEqual(['todo', 'Haus', 'Auto'])
    saveCollapsed(new Set(['h']))
    expect([...loadCollapsed()]).toEqual(['h'])
    localStorage.setItem('docs.tagTree.collapsed', '{not json')
    expect(loadCollapsed().size).toBe(0)
  })
})
