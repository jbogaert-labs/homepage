// De openbare statuspagina volgt het systeem van de bezoeker, zonder iets te onthouden: npm test.
import assert from 'node:assert/strict'
import { test } from 'node:test'

const store = new Map([['hp-modus', 'donker']])
globalThis.localStorage = { getItem: (k) => store.get(k) ?? null, setItem: (k, v) => store.set(k, v), removeItem: (k) => store.delete(k) }
globalThis.document = { documentElement: { dataset: {} } }
let wissel
const media = { matches: true, addEventListener: (_, f) => { wissel = f } }
globalThis.window = { matchMedia: () => media, dispatchEvent() {} }

const { bootModus, huidig, kiesModus } = await import('./kleurmodus.js')

test('statuspagina: het systeem beslist, de keuze van het dashboard blijft staan', () => {
  bootModus(true)
  assert.equal(huidig(), 'light')
  assert.equal(store.get('hp-modus'), 'donker')
  media.matches = false
  wissel()
  assert.equal(huidig(), 'dark')
})

test('dashboard: de bewaarde keuze, zonder keuze donker', () => {
  media.matches = true
  store.delete('hp-modus')
  bootModus()
  assert.equal(huidig(), 'dark')
  kiesModus('licht')
  assert.equal(store.get('hp-modus'), 'licht')
  bootModus()
  assert.equal(huidig(), 'light')
})
