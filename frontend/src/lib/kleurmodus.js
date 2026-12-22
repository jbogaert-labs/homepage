// Donker, licht of volgens het systeem: per gebruiker (bewaard op de server, routers/auth.py) en per toestel onthouden
// zodat de pagina meteen in de goede modus start, ook op het loginscherm. Zonder keuze: donker, zoals altijd.
const KEY = 'hp-modus'
export const MODI = ['donker', 'licht', 'systeem']

let keuze = 'donker'
let media = null

/** De modus die nu geldt: 'dark' of 'light'. */
export function huidig() {
  if (typeof document === 'undefined') return 'dark'
  return document.documentElement.dataset.mode === 'light' ? 'light' : 'dark'
}

export const gekozen = () => keuze

function zet() {
  const licht = keuze === 'licht' || (keuze === 'systeem' && !!media?.matches)
  const root = document.documentElement
  if (licht) root.dataset.mode = 'light'
  else delete root.dataset.mode
  window.dispatchEvent(new Event('hp:modus'))
}

/** Een keuze toepassen (en op dit toestel onthouden). Een onbekende waarde = donker. */
export function kiesModus(m) {
  keuze = MODI.includes(m) ? m : 'donker'
  try {
    if (keuze === 'donker') localStorage.removeItem(KEY)
    else localStorage.setItem(KEY, keuze)
  } catch { /* geen opslag */ }
  if (typeof window === 'undefined') return
  if (!media && window.matchMedia) {
    media = window.matchMedia('(prefers-color-scheme: light)')
    media.addEventListener?.('change', () => { if (keuze === 'systeem') zet() })
  }
  zet()
}

/** Bij het opstarten: wat dit toestel nog weet. */
export function bootModus() {
  let m = 'donker'
  try { m = localStorage.getItem(KEY) || 'donker' } catch { /* geen opslag */ }
  kiesModus(m)
}
