// The colour scheme (Konventionen building block wb-themes, public/wb-themes.js loaded before the app): Werkbank,
// Solarized and SolidCraft, light and dark, each with a contrast look; "auto" follows the system with Werkbank.
// Per browser (localStorage "wb-theme", "wb-look"), the same names and values as in the other apps of the suite.
import { useEffect, useState } from 'react'

export type Scheme = 'auto' | 'wbLight' | 'wbDark' | 'solLight' | 'solDark' | 'scLight' | 'scDark'
export type Look = 'standard' | 'contrast'
type WbThemes = {
  schemes: Scheme[]; looks: Look[]; scheme: Scheme; look: Look; shown: Scheme; dark: boolean
  setScheme(s: Scheme): void; setLook(l: Look): void; onChange(fn: (scheme: Scheme, look: Look) => void): () => void
}
declare global { interface Window { WbThemes?: WbThemes } }

export const SCHEMES: Scheme[] = ['auto', 'wbLight', 'wbDark', 'solLight', 'solDark', 'scLight', 'scDark']

/** The chosen scheme and look and how to change them; without the script (tests) the defaults, unchangeable. */
export function useTheme(): { scheme: Scheme; look: Look; setScheme: (s: Scheme) => void; setLook: (l: Look) => void } {
  const wb = window.WbThemes
  const [, bump] = useState(0)
  useEffect(() => wb?.onChange(() => bump(n => n + 1)), [wb])
  return {
    scheme: wb?.scheme ?? 'auto', look: wb?.look ?? 'standard',
    setScheme: s => wb?.setScheme(s), setLook: l => wb?.setLook(l),
  }
}

// The icon style (Konventionen building block wb-icons): "auto" takes the one the colour scheme prefers (Werkbank
// fine, the others colour). Per browser in localStorage "wb-icons", set as data-icons on <html>.
export type IconStyle = 'auto' | 'fine' | 'accent' | 'grey' | 'colour' | 'solid'
export const ICON_STYLES: IconStyle[] = ['auto', 'fine', 'accent', 'grey', 'colour', 'solid']
const ICONS_KEY = 'wb-icons'

function storedIconStyle(): IconStyle {
  try {
    const v = localStorage.getItem(ICONS_KEY) as IconStyle | null
    return v && ICON_STYLES.includes(v) ? v : 'auto'
  } catch { return 'auto' }
}

/** Puts the chosen icon style on <html>; again whenever the colour scheme changes (auto depends on it). */
export function applyIconStyle(): void {
  const wb = window.WbThemes
  // with more colour (below) "auto" takes the coloured icons whatever the scheme prefers
  const choice = storedIconStyle() === 'auto' && storedColour() === 'vivid' ? 'colour' : storedIconStyle()
  const style = window.wbIcon?.style(choice, wb?.shown) ?? 'colour'
  document.documentElement.dataset.icons = style
}

let iconsWired = false
function wireIcons(): void {
  if (iconsWired) return
  iconsWired = true
  window.WbThemes?.onChange(applyIconStyle)
  window.addEventListener('storage', e => {
    if (e.key === COLOUR_KEY) applyColour()
    if (e.key === ICONS_KEY || e.key === COLOUR_KEY) applyIconStyle()
  })
}

export function useIconStyle(): { style: IconStyle; setStyle: (s: IconStyle) => void } {
  const [style, set] = useState(storedIconStyle)
  return {
    style,
    setStyle: s => {
      try { localStorage.setItem(ICONS_KEY, s) } catch { /* private mode: this page only */ }
      set(s); applyIconStyle()
    },
  }
}

export function initIconStyle(): void { wireIcons(); applyColour(); applyIconStyle() }

// More colour (owner 2026-12-28: „Ein bisschen mehr Farbe in der Oberfläche. Optional zumindest.“): "subtle" (default)
// is the look of before; "vivid" adds colour from the current scheme's tokens (styles.css, `[data-colour="vivid"]`):
// accents per document type and tag colour, coloured menu icons, tinted tiles, section bars, stack facts by state.
// Docs' own attribute and key (data-colour, localStorage "docs-colour"), per browser like the scheme; it could move
// into the building block wb-themes once other apps of the suite want it (README).
export type Colour = 'subtle' | 'vivid'
export const COLOURS: Colour[] = ['subtle', 'vivid']
const COLOUR_KEY = 'docs-colour'
let picked: Colour | null = null  // without localStorage (private mode): the choice of this page

function storedColour(): Colour {
  try {
    const v = localStorage.getItem(COLOUR_KEY) as Colour | null
    return v && COLOURS.includes(v) ? v : picked ?? 'subtle'
  } catch { return picked ?? 'subtle' }
}

/** Puts the chosen colour on <html> (data-colour), before the first paint (main.tsx). */
export function applyColour(): void {
  document.documentElement.dataset.colour = storedColour()
}

export function useColour(): { colour: Colour; setColour: (c: Colour) => void } {
  const [colour, set] = useState(storedColour)
  return {
    colour,
    setColour: c => {
      picked = c
      try { localStorage.setItem(COLOUR_KEY, c) } catch { /* private mode: this page only */ }
      set(c); applyColour(); applyIconStyle()
    },
  }
}
