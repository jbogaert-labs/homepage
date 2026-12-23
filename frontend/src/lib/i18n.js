// Meertaligheid (2026-12-13): alle teksten staan in src/lib/i18n/<taal>.json, één bestand per taal. Een taal
// toevoegen = alleen een bestand toevoegen (met "_naam": de naam van de taal in die taal zelf); de backend
// (routers/taal.py) leest dezelfde map voor de lijst van talen.
//
// Welke taal: de keuze van de gebruiker, anders de standaardtaal van de installatie (Weergave → Taal, of
// HOMEPAGE_TAAL), anders Engels. Ontbreekt een tekst in een taal, dan de Engelse; ontbreekt die ook, dan de sleutel.
// Een andere taal kiezen herlaadt de pagina: zo hoeft niets in het dashboard live mee te veranderen.
//
// Teksten: t('over.titel'), met variabelen t('over.bijwerken_naar', { tag: 'v1.2.0' }) → "Update to {tag}".

export const FALLBACK = 'en'
const STORE = 'hp-taal'
// Een taal die iemand op dit toestel uitdrukkelijk koos vóór er een account is (eerste-accountpagina): gaat voor.
const GEKOZEN = 'hp-taal-gekozen'

const state = { lang: FALLBACK, dict: {}, fallback: {} }

/** Vertaal met expliciete woordenboeken (los te testen, zonder Vite). */
export function translate(dict, fallback, key, vars) {
  let s = dict[key] ?? fallback[key]
  if (typeof s !== 'string') return key
  if (vars) s = s.replace(/\{(\w+)\}/g, (m, k) => (vars[k] ?? m))
  return s
}

export const t = (key, vars) => translate(state.dict, state.fallback, key, vars)
const ESC = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }
/** Tekst veilig in HTML: < > & " ' als entiteit. */
export const escHtml = (v) => String(v ?? '').replace(/[&<>"']/g, (c) => ESC[c])
/** Voor {@html}: de vertaling mag opmaak bevatten, de variabelen (namen, adressen, paden) worden ge-escaped. */
export const tHtml = (key, vars) =>
  t(key, vars && Object.fromEntries(Object.entries(vars).map(([k, v]) => [k, escHtml(v)])))
/** Voor de tests (node --test, zonder Vite): een woordenboek rechtstreeks zetten. */
export function useDict(code, dict, fallback = {}) { Object.assign(state, { lang: code, dict, fallback }) }
export const lang = () => state.lang
// Een vaste tabel in een module (die laadt voor initI18n): de vertaling pas bij het lezen. { sleutel: 'i18n.sleutel' }.
export const lazy = (keys) => new Proxy(keys, { get: (o, k) => (typeof k === 'string' && Object.hasOwn(o, k) ? t(o[k]) : o[k]) })
/** Voor toLocaleString: Nederlands zoals in België (zoals het dashboard altijd deed), de rest zoals de taal zelf. */
export const dateLocale = () => (state.lang === 'nl' ? 'nl-BE' : state.lang === 'en' ? 'en-GB' : state.lang)

/** De talen die er zijn (bestanden in i18n/), zonder ze te laden. */
// @ts-ignore import.meta.glob bestaat alleen in Vite (niet in node --test, dat dit niet aanroept).
const files = () => import.meta.glob('./i18n/*.json')
export const codes = () => Object.keys(files()).map((p) => p.replace(/^.*\/(\w+)\.json$/, '$1'))

async function load(code) {
  const f = files()[`./i18n/${code}.json`]
  if (!f) return null
  // Een haperende lijn: nog één keer. (vite:preloadError in main.js kan de import zonder inhoud laten slagen.)
  for (let i = 0; i < 2; i++) {
    try { const m = await f(); if (m?.default) return m.default } catch { /* nog eens */ }
  }
  return null
}

// Talen met elke tekst van het Engels (vite.config.js telt ze bij het bouwen): die hebben het Engels niet nodig, en dat
// scheelt een derde van wat een Nederlandstalige bij de start ophaalt.
// @ts-ignore __TALEN_VOLLEDIG__ bestaat alleen in de build van Vite.
const volledig = (code) => typeof __TALEN_VOLLEDIG__ !== 'undefined' && __TALEN_VOLLEDIG__.includes(code)

/** Zet de taal (bij het opstarten, voor het dashboard getoond wordt). */
export async function setLang(code) {
  const want = codes().includes(code) ? code : FALLBACK
  let [dict, fallback] = await Promise.all([load(want), want === FALLBACK || volledig(want) ? null : load(FALLBACK)])
  if (!dict && !fallback && want !== FALLBACK) fallback = await load(FALLBACK)
  // Zonder teksten is er niets te tonen: main.js zegt dat dan zelf.
  if (!dict && !fallback) throw new Error('i18n')
  state.lang = want
  state.dict = dict || {}
  state.fallback = fallback || dict || {}
  try { localStorage.setItem(STORE, want) } catch { /* privévenster */ }
  if (typeof document !== 'undefined') document.documentElement.lang = want
}

/** Bij het opstarten: meteen de taal die dit toestel nog weet, en wat de server zegt (hoogstens 2 s wachten). */
export async function initI18n() {
  let saved = null
  try { saved = localStorage.getItem(STORE) } catch { /* */ }
  let gekozen = null
  try { gekozen = localStorage.getItem(GEKOZEN) } catch { /* */ }
  // Alvast ophalen terwijl de server de taal zegt: bijna altijd dezelfde als de vorige keer.
  if (gekozen || saved) load(gekozen || saved)
  let server = null
  try {
    const ctl = new AbortController()
    const timer = setTimeout(() => ctl.abort(), 2000)
    const r = await fetch('/api/taal', { credentials: 'same-origin', signal: ctl.signal, headers: { 'X-Requested-With': 'homepage' } })
    clearTimeout(timer)
    if (r.ok) server = (await r.json()).taal
  } catch { /* offline of oude backend: wat het toestel nog weet */ }
  await setLang(gekozen || server || saved || navigator.language?.slice(0, 2) || FALLBACK)
}

/** De taal kiezen op een pagina zonder account (eerste account): onthouden op dit toestel en de pagina herladen. */
export function chooseLang(code) {
  try { localStorage.setItem(GEKOZEN, code) } catch { /* privévenster */ }
  location.reload()
}
