// Kleuren van de plugin Huisstijl, zonder Svelte (ook te testen met node --test).

/** "#1e90ff" -> "30, 144, 255", of null. */
export function hexToRgb(hex) {
  const m = /^#([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2})$/i.exec(hex || '')
  return m ? m.slice(1).map((h) => parseInt(h, 16)).join(', ') : null
}

/** [r, g, b] (0-255) -> "#rrggbb". */
export function rgbToHex(rgb) {
  return '#' + rgb.map((v) => Math.max(0, Math.min(255, Math.round(+v || 0))).toString(16).padStart(2, '0')).join('')
}

/** Een palet om snel uit te kiezen; de kleurkiezer kan elke andere kleur. */
export const PALET = ['#aaaaaa', '#1e90ff', '#22c3a6', '#8fd65a', '#f2c14e', '#f28c38', '#e5484d', '#d65db1', '#8b6cf0']

// Contrast volgens WCAG 2: relatieve luminantie en de verhouding tussen twee kleuren.
const lin = (c) => { c /= 255; return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4 }
const parts = (hex) => (hexToRgb(hex) || '0, 0, 0').split(', ').map(Number)

/** Relatieve luminantie (0 = zwart, 1 = wit). */
export function luminance(hex) {
  const [r, g, b] = parts(hex).map(lin)
  return 0.2126 * r + 0.7152 * g + 0.0722 * b
}

/** Contrastverhouding (1 tot 21). */
export function contrast(a, b) {
  const [x, y] = [luminance(a), luminance(b)].sort((p, q) => q - p)
  return (x + 0.05) / (y + 0.05)
}

/** Tekst op een knop in de accentkleur: bijna zwart op een lichte kleur, wit op een donkere (grens 0,179). */
export function onAccent(hex) {
  return luminance(hex) > 0.179 ? '#111111' : '#ffffff'
}

/** a gemengd met b: deel = het aandeel van a (0 tot 1). */
export function mix(a, b, deel) {
  const p = parts(a)
  const q = parts(b)
  return rgbToHex(p.map((v, i) => v * deel + q[i] * (1 - deel)))
}

/** De achtergrond van een kaart per modus: daartegen moet het accent leesbaar zijn. */
export const KAART = { dark: '#101010', light: '#ffffff' }

/** Het accent voor links en randen in deze modus: zo weinig mogelijk aangepast, tot minstens 4,5:1 tegen de kaart.
 *  Op donker wordt een te donkere kleur lichter gemengd, op licht een te lichte donkerder. */
export function readable(hex, mode = 'dark', min = 4.5) {
  const bg = KAART[mode] || KAART.dark
  const naar = mode === 'light' ? '#000000' : '#ffffff'
  for (let i = 0; i <= 20; i++) {
    const c = mix(hex, naar, 1 - i / 20)
    if (contrast(c, bg) >= min) return c
  }
  return naar
}
