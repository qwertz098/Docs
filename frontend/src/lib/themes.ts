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
