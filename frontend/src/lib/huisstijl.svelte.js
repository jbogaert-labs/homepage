// Plugins Huisstijl en Loginscherm (2026-12-07): eigen logo, naam en accentkleur. De backend staat in
// backend/app/routers/huisstijl.py. De kleur komt op <body> als --accent ("r, g, b", zoals app.css), zodat ze voorgaat
// op het thema van cssthema (dat op <html> staat) en terugvalt zodra de plugin uit staat.
import { api } from './api.js'
import { hexToRgb, onAccent, mix, readable, KAART } from './huisstijl.js'
import { huidig } from './kleurmodus.js'

export { hexToRgb, rgbToHex, PALET } from './huisstijl.js'

export const stijl = $state({ logo: null, titel: null, accent: null })

// Bij een andere modus (donker/licht) het accent opnieuw aanpassen.
let laatste = null
if (typeof window !== 'undefined') window.addEventListener('hp:modus', () => applyHuisstijl(laatste))

export function applyHuisstijl(cfg) {
  const on = cfg && (cfg.actief ?? cfg.aan)
  const rgb = on ? hexToRgb(cfg.accent) : null
  laatste = cfg
  if (typeof document !== 'undefined') {
    const st = document.body.style
    const mode = huidig()
    if (rgb) {
      const ink = readable(cfg.accent, mode)
      st.setProperty('--accent', rgb)
      st.setProperty('--accent-ink', ink)
      st.setProperty('--link', ink)
      st.setProperty('--on-accent', onAccent(cfg.accent))
      st.setProperty('--selection', mix(cfg.accent, KAART[mode], 0.22))
    } else {
      for (const p of ['--accent', '--accent-ink', '--link', '--on-accent', '--selection']) st.removeProperty(p)
    }
    document.body.classList.toggle('accent', !!rgb)
  }
  stijl.accent = on ? cfg.accent || null : null
  stijl.titel = on ? cfg.titel || null : null
  if (stijl.titel && typeof document !== 'undefined') document.title = stijl.titel
  stijl.logo = on ? (typeof cfg.logo === 'string' ? cfg.logo : cfg.logo?.url) || null : null
}

/** In het dashboard (met login). */
export async function loadHuisstijl() {
  try { applyHuisstijl(await api('/huisstijl')) } catch { applyHuisstijl(null) }
}

/** Op het loginscherm (zonder login): alleen als de plugin Loginscherm aan staat. */
export async function loadLoginstijl() {
  try { applyHuisstijl(await api('/openbaar/huisstijl')) } catch { applyHuisstijl(null) }
}
