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
