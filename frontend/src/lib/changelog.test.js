// "Wat is er nieuw" is tweetalig: elk item van changelog.js heeft zijn Engelse tekst in changelog.en.js, met evenveel
// punten en instelstappen, zodat geen enkel item in het Engels half Nederlands blijft.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { CHANGELOG } from './changelog.js'
import { CHANGELOG_EN } from './changelog.en.js'

test('elk item heeft een Engelse tekst', () => {
  const missing = CHANGELOG.filter((e) => !CHANGELOG_EN[e.nr]).map((e) => e.nr)
  assert.deepEqual(missing, [])
  const extra = Object.keys(CHANGELOG_EN).map(Number).filter((nr) => !CHANGELOG.some((e) => e.nr === nr))
  assert.deepEqual(extra, [])
})

test('evenveel punten en instelstappen', () => {
  for (const e of CHANGELOG) {
    const en = CHANGELOG_EN[e.nr]
    assert.ok(en.titel?.trim(), `${e.nr}: titel`)
    assert.equal(en.items.length, e.items.length, `${e.nr}: items`)
    assert.equal((en.instellen ?? []).length, (e.instellen ?? []).length, `${e.nr}: instellen`)
    for (const s of [en.titel, ...en.items, ...(en.instellen ?? [])]) assert.ok(s.trim(), `${e.nr}: lege tekst`)
  }
})

test('de Engelse tekst is geen kopie van de Nederlandse', () => {
  // Een titel of punt mag gelijk zijn als het alleen namen zijn (bv. "Transmission", "SNMP v1"), niet allemaal.
  const same = CHANGELOG.filter((e) => CHANGELOG_EN[e.nr].items.join() === e.items.join()).map((e) => e.nr)
  assert.deepEqual(same, [])
})
