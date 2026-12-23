// Zonder login vraagt api() zelf een login voor wat meer is dan bekijken (security review 20/12): npm test.
import assert from 'node:assert/strict'
import { test } from 'node:test'

const listeners = []
globalThis.window = {
  addEventListener: (n, f) => listeners.push([n, f]),
  removeEventListener: () => {},
  dispatchEvent: (e) => { for (const [n, f] of listeners) if (n === e.type) f(e) },
}
globalThis.CustomEvent = class { constructor(type, o) { this.type = type; this.detail = o?.detail } }
globalThis.Event = class { constructor(type) { this.type = type } }

const { api, ApiError, metLogin, setZonderLogin } = await import('./api.js')

let answers = []
const calls = []
globalThis.fetch = async (url, init) => {
  calls.push(`${init.method} ${url}`)
  const [status, body] = answers.shift()
  return { ok: status < 300, status, statusText: '', text: async () => JSON.stringify(body) }
}
const refused = [403, { detail: 'reauth_required' }]

let dialog = null
window.addEventListener('hp:reauth', (e) => { e.detail.handled = true; dialog(e.detail) })

test('zonder login: inloggen en één keer opnieuw', async () => {
  setZonderLogin(true)
  calls.length = 0
  let asked = 0
  dialog = (d) => { asked++; d.resolve() }
  answers = [refused, [200, { ok: 1 }]]
  assert.deepEqual(await api('/services/1', { method: 'PATCH', body: {} }), { ok: 1 })
  assert.equal(asked, 1)
  assert.deepEqual(calls, ['PATCH /api/services/1', 'PATCH /api/services/1'])
})

test('afgebroken: lezen vraagt het daarna niet meer, een knop wel', async () => {
  setZonderLogin(true)
  let asked = 0
  dialog = (d) => { asked++; d.reject(new Error('afgebroken')) }
  answers = [refused]
  await assert.rejects(api('/cron'), (e) => e instanceof ApiError && e.status === 403 && e.message !== 'reauth_required')
  answers = [refused]
  await assert.rejects(api('/cron'), ApiError)
  assert.equal(asked, 1)
  answers = [refused]
  await assert.rejects(api('/services', { method: 'POST', body: {} }), ApiError)
  assert.equal(asked, 2)
})

test('met een echte sessie: zoals vroeger, geen venster', async () => {
  setZonderLogin(false)
  let asked = 0
  dialog = () => { asked++ }
  answers = [refused]
  await assert.rejects(api('/sleutels', { method: 'POST', body: {} }), (e) => e.message === 'reauth_required')
  assert.equal(asked, 0)
})

test('metLogin: eerst inloggen, één keer, en het dashboard hoort het', async () => {
  let news = 0
  window.addEventListener('hp:ingelogd', () => { news++ })
  setZonderLogin(true)
  dialog = (d) => d.reject(new Error('afgebroken'))
  assert.equal(await metLogin(), false)
  assert.equal(news, 0)
  let asked = 0
  dialog = (d) => { asked++; d.resolve() }
  assert.equal(await metLogin(), true)
  assert.equal(await metLogin(), true)
  assert.deepEqual([asked, news], [1, 1])
})

// --- een trage of verdwenen verbinding (webserveronderzoek 23/12) ---

const echt = globalThis.fetch
const antwoord = (status, text, type = 'application/json') => ({
  ok: status < 300, status, statusText: 'x', text: async () => text, headers: new Headers({ 'content-type': type }),
})
const stil = (_, init) => new Promise((_, nee) => {
  init.signal.addEventListener('abort', () => nee(Object.assign(new Error('aborted'), { name: 'AbortError' })))
})

test('geen antwoord op tijd: status 0 met uitleg, zelf afgebroken blijft AbortError', async (c) => {
  c.after(() => { globalThis.fetch = echt })
  globalThis.fetch = stil
  await assert.rejects(api('/x', { timeout: 20 }), (e) => e instanceof ApiError && e.status === 0 && e.message === 'api.te_traag')
  const ctl = new AbortController()
  const p = api('/x', { signal: ctl.signal })
  ctl.abort()
  await assert.rejects(p, { name: 'AbortError' })
  // Ook als alleen de inhoud blijft hangen, na de koppen.
  globalThis.fetch = async (u, init) => ({ ...antwoord(200, ''), text: () => stil(u, init) })
  await assert.rejects(api('/x', { timeout: 20 }), (e) => e.status === 0)
  globalThis.fetch = async () => { throw new TypeError('Failed to fetch') }
  await assert.rejects(api('/x'), (e) => e instanceof ApiError && e.status === 0 && e.message === 'api.geen_antwoord')
})

test('een proxy ertussen: uitleg in plaats van Bad Gateway, en een loginpagina is geen antwoord', async (c) => {
  c.after(() => { globalThis.fetch = echt })
  for (const [status, key] of [[502, 'api.server_weg'], [504, 'api.server_weg'], [413, 'api.te_groot']]) {
    globalThis.fetch = async () => antwoord(status, '<html>nginx</html>', 'text/html')
    await assert.rejects(api('/x'), (e) => e.status === status && e.message === key)
  }
  globalThis.fetch = async () => antwoord(502, '{"detail":"van de API"}')
  await assert.rejects(api('/x'), (e) => e.message === 'van de API')
  globalThis.fetch = async () => antwoord(200, '<html>login</html>', 'text/html; charset=utf-8')
  await assert.rejects(api('/x'), (e) => e.status === 0 && e.message === 'api.andere_pagina')
  assert.equal(await api('/noodplan/document?taal=nl'), '<html>login</html>')
})

test('dubbelklik: dezelfde wijziging gaat één keer weg, daarna weer opnieuw', async (c) => {
  c.after(() => { globalThis.fetch = echt })
  let n = 0
  let los
  globalThis.fetch = () => { n++; return new Promise((ja) => { los = () => ja(antwoord(200, `{"n":${n}}`)) }) }
  const een = api('/webhooks', { method: 'POST', body: { a: 1 } })
  const twee = api('/webhooks', { method: 'POST', body: { a: 1 } })
  assert.equal(n, 1)
  los()
  assert.deepEqual(await Promise.all([een, twee]), [{ n: 1 }, { n: 1 }])
  const drie = api('/webhooks', { method: 'POST', body: { a: 1 } })
  assert.equal(n, 2)
  const ander = api('/webhooks', { method: 'POST', body: { a: 2 } })
  assert.equal(n, 3)
  los()
  await ander
  void drie
})

test('poll: geen tweede lading zolang de vorige loopt', async (c) => {
  c.mock.timers.enable({ apis: ['setInterval', 'Date'] })
  globalThis.document = { hidden: false, addEventListener() {}, removeEventListener() {} }
  c.after(() => { delete globalThis.document })
  const { poll } = await import('./api.js')
  let n = 0
  let klaar
  const stop = poll(() => { n++; return new Promise((ja) => { klaar = ja }) }, 5000)
  c.mock.timers.tick(5000)
  c.mock.timers.tick(5000)
  assert.equal(n, 1)
  klaar()
  await new Promise((r) => setImmediate(r))
  c.mock.timers.tick(5000)
  assert.equal(n, 2)
  // Blijft er een hangen, dan na een halve minuut toch opnieuw.
  c.mock.timers.tick(30000)
  assert.equal(n, 3)
  stop()
})
