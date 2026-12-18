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
  const style = window.wbIcon?.style(storedIconStyle(), wb?.shown) ?? 'colour'
  document.documentElement.dataset.icons = style
}

let iconsWired = false
function wireIcons(): void {
  if (iconsWired) return
  iconsWired = true
  window.WbThemes?.onChange(applyIconStyle)
  window.addEventListener('storage', e => { if (e.key === ICONS_KEY) applyIconStyle() })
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

export function initIconStyle(): void { wireIcons(); applyIconStyle() }
