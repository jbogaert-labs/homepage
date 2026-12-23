// Kleine wrapper rond fetch. De X-Requested-With-header is de CSRF-bescherming van de API.
import { apiFailed } from './errorring.js'
import { lang, t } from './i18n.js'

export class ApiError extends Error {
  constructor(message, status) {
    super(message)
    this.status = status
  }
}

// Een Blob als body gaat zoals hij is (een stuk van een upload), al de rest als JSON. signal: afbreken.
// Zonder login (een toestel thuis zonder echte sessie) mag je het dashboard alleen bekijken (security review 20/12).
// Vraagt iets anders een login, dan toont api() zelf het inlogvenster (ReauthDialog) en probeert het één keer opnieuw.
// Breekt de gebruiker dat venster af, dan vraagt lezen het niet meer opnieuw (een venster dat elke paar seconden
// ververst, zou het anders steeds openen); een knop die iets doet, vraagt het wel weer.
let zonderLogin = false
let lezenAfgebroken = false
export function setZonderLogin(v) { zonderLogin = !!v; lezenAfgebroken = false }

// Dezelfde wijziging die nog loopt (een dubbele klik, een trage lijn): geen tweede verzoek, wel hetzelfde antwoord.
// Lezen niet: na een wijziging moet wat je leest vers zijn. Een stuk van een upload of iets met signal ook niet.
const bezig = new Map()

/** timeout: na zoveel ms zonder antwoord opgeven. Lezen standaard na 90 s; een wijziging wacht tot ze klaar is. */
export function api(path, opts = {}) {
  const { method = 'GET', body, signal } = opts
  if (method === 'GET' || signal || (typeof Blob !== 'undefined' && body instanceof Blob)) return vraag(path, opts)
  const key = `${method} ${path} ${body === undefined ? '' : JSON.stringify(body)}`
  if (!bezig.has(key)) bezig.set(key, vraag(path, opts).finally(() => bezig.delete(key)))
  return bezig.get(key)
}

async function vraag(path, opts) {
  try {
    return await call(path, opts)
  } catch (e) {
    if (!(zonderLogin && e instanceof ApiError && e.status === 403 && e.message === 'reauth_required')) throw e
    const lezen = (opts.method || 'GET') === 'GET'
    if (lezen && lezenAfgebroken) throw new ApiError(t('api.login_nodig'), 403)
    try {
      await requestReauth()
    } catch {
      if (lezen) lezenAfgebroken = true
      throw new ApiError(t('api.login_nodig'), 403)
    }
    ingelogd()
    return await call(path, opts)
  }
}

// Vanaf nu een echte sessie. Wat zonder login geladen werd, is beperkt (geen instellingen, notities of foutdetails):
// Dashboard laadt het opnieuw.
function ingelogd() {
  zonderLogin = false
  window.dispatchEvent(new Event('hp:ingelogd'))
}

/** Vóór het bewerken van iets dat zonder login beperkt geladen is ("beperkt" in het antwoord): eerst echt inloggen, en
 *  dan zelf opnieuw ophalen. Anders wist bewaren wat er niet bij zat. Geeft false als de gebruiker afbreekt. */
export async function metLogin() {
  if (!zonderLogin) return true
  try { await requestReauth() } catch { return false }
  ingelogd()
  return true
}

// Een antwoord van iets anders dan het dashboard: een proxy ertussen (nginx, NPM, Cloudflare) zonder uitleg in JSON.
const tussenin = (status) => (status === 413 ? t('api.te_groot') : [502, 503, 504].includes(status) || (status >= 520 && status <= 526)
  ? t('api.server_weg', { status }) : null)

const LEZEN_MS = 90000

async function call(path, { method = 'GET', body, signal, timeout = method === 'GET' ? LEZEN_MS : 0 } = {}) {
  // X-Taal: de backend antwoordt in de taal van de pagina (backend/app/i18n.py).
  const headers = { 'X-Requested-With': 'homepage', 'X-Taal': lang() }
  const raw = typeof Blob !== 'undefined' && body instanceof Blob
  if (body !== undefined) headers['Content-Type'] = raw ? 'application/octet-stream' : 'application/json'
  // Een verbinding die blijft hangen (van wifi naar 4G, een vastgelopen server) geeft zelf geen fout: zelf opgeven.
  const ctl = new AbortController()
  const stop = () => ctl.abort()
  if (signal?.aborted) stop()
  signal?.addEventListener('abort', stop)
  let teLaat = false
  const klok = timeout ? setTimeout(() => { teLaat = true; stop() }, timeout) : null
  let r, text
  try {
    r = await fetch('/api' + path, {
      method,
      headers,
      credentials: 'same-origin',
      signal: ctl.signal,
      body: body === undefined ? undefined : raw ? body : JSON.stringify(body),
    })
    text = await r.text()
  } catch (e) {
    // Zelf afgebroken: geen fout voor de diagnose.
    if (e?.name === 'AbortError' && !teLaat) throw e
    // Geen antwoord (geen netwerk, de server herstart, te lang gewacht): status 0, met uitleg in de taal van de pagina.
    apiFailed(method, '/api' + path, 0, teLaat ? `timeout ${timeout} ms` : e?.message)
    throw new ApiError(t(teLaat ? 'api.te_traag' : 'api.geen_antwoord'), 0)
  } finally {
    clearTimeout(klok)
    signal?.removeEventListener('abort', stop)
  }
  let data = null
  try { data = text ? JSON.parse(text) : null } catch { data = text }
  // 200 met een pagina: het loginscherm van een proxy (Cloudflare Access, Authentik) in plaats van de API. Alleen het
  // noodplan is zelf HTML.
  if (r.ok && r.headers?.get('content-type')?.startsWith('text/html') && !path.startsWith('/noodplan/document')) {
    apiFailed(method, '/api' + path, r.status, 'text/html')
    throw new ApiError(t('api.andere_pagina'), 0)
  }
  if (!r.ok) {
    const d = data?.detail
    // Zonder uitleg van de API (bv. een 502/504 van een proxy ertussen) en zonder statusText (leeg over HTTP/2,
    // zoals via NPM of Cloudflare): dan toch iets leesbaars, met de code.
    const msg = typeof d === 'string' ? d : Array.isArray(d) ? d.map((x) => String(x.msg).replace(/^Value error, /, '')).join(', ') : tussenin(r.status) || r.statusText || t('api.mislukt', { status: r.status })
    apiFailed(method, '/api' + path, r.status, msg)
    if (r.status === 401 && !path.startsWith('/auth/')) window.dispatchEvent(new Event('hp:unauth'))
    if (r.status === 403 && msg.startsWith('buiten:')) {
      signalOutside(msg)
      throw new ApiError(outsideMessage(msg), 403)
    }
    throw new ApiError(msg, r.status)
  }
  return data
}

// Herhaalt fn elke ms milliseconden, maar niet zolang het tabblad verborgen is.
// Komt het tabblad terug in beeld, dan meteen een verse lading. Geeft een stopfunctie terug.
// Loopt de vorige lading nog (een trage lijn), dan geen tweede ernaast; na een halve minuut toch opnieuw.
const WACHT_MS = 30000
export function poll(fn, ms) {
  let sinds = 0
  const vis = () => {
    if (document.hidden || (sinds && Date.now() - sinds < WACHT_MS)) return
    const r = fn()
    if (typeof r?.then !== 'function') return
    const start = (sinds = Date.now())
    const klaar = () => { if (sinds === start) sinds = 0 }
    r.then(klaar, klaar)
  }
  const t = setInterval(vis, ms)
  document.addEventListener('visibilitychange', vis)
  return () => { clearInterval(t); document.removeEventListener('visibilitychange', vis) }
}

// Gevoelige acties vragen een recente 2FA-bevestiging. withReauth voert fn uit; antwoordt de
// server "reauth_required", dan vraagt ReauthDialog de code en probeert het één keer opnieuw.
export function requestReauth() {
  return new Promise((resolve, reject) => {
    const detail = { resolve, reject, handled: false }
    window.dispatchEvent(new CustomEvent('hp:reauth', { detail }))
    // Geen ReauthDialog op de pagina (bv. het loginscherm): niet eeuwig wachten.
    if (!detail.handled) reject(new ApiError('reauth_required', 403))
  })
}

export async function withReauth(fn) {
  try {
    return await fn()
  } catch (e) {
    if (!(e instanceof ApiError && e.status === 403 && e.message === 'reauth_required')) throw e
    await requestReauth()
    return await fn()
  }
}

// Buitenmodus: van buitenaf (via Cloudflare of een publiek IP) staan sommige functies uit. De server antwoordt dan
// "buiten:<functie>"; het dashboard toont een venster om ze voor één uur aan te zetten.
const OUTSIDE_KEYS = ['terminal', 'updates', 'acties', 'downloads']
export const outsideName = (f) => (OUTSIDE_KEYS.includes(f) ? t(`buiten.functie.${f}`) : f)
export const outsideMessage = (detail) => t('buiten.gaat_niet', { functie: outsideName(detail.slice(7)) })
export function signalOutside(detail) {
  window.dispatchEvent(new CustomEvent('hp:outside', { detail: { feature: detail.slice(7) } }))
}
