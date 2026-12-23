import { test } from 'node:test'
import assert from 'node:assert/strict'
import { hexToRgb, rgbToHex, PALET } from './huisstijl.js'

test('huisstijl: hex en rgb heen en terug', () => {
  assert.equal(hexToRgb('#1E90FF'), '30, 144, 255')
  assert.equal(hexToRgb('#12345'), null)
  assert.equal(hexToRgb('rood'), null)
  assert.equal(rgbToHex([30, 144, 255]), '#1e90ff')
  assert.equal(rgbToHex([300, -4, 'x']), '#ff0000')
  for (const c of PALET) assert.equal(rgbToHex(hexToRgb(c).split(', ')), c)
})

import { luminance, contrast, onAccent, mix, readable, KAART } from './huisstijl.js'

test('huisstijl: contrast en luminantie volgens WCAG', () => {
  assert.equal(luminance('#000000'), 0)
  assert.equal(luminance('#ffffff'), 1)
  assert.equal(Math.round(contrast('#000000', '#ffffff')), 21)
  assert.equal(contrast('#777777', '#777777'), 1)
})

test('huisstijl: knoptekst bijna zwart of wit volgens de grens 0,179', () => {
  assert.equal(onAccent('#f2c14e'), '#111111')
  assert.equal(onAccent('#1e3a8a'), '#ffffff')
  assert.equal(onAccent('#aaaaaa'), '#111111')
  // vlak bij de grens: telt wat de luminantie zegt
  assert.equal(onAccent('#757575'), '#ffffff')
  assert.equal(onAccent('#767676'), '#111111')
})

test('huisstijl: selectiekleur = 22% accent op de achtergrond', () => {
  assert.equal(mix('#ff0000', '#000000', 0.22), '#380000')
  assert.equal(mix('#1e90ff', '#ffffff', 1), '#1e90ff')
})

test('huisstijl: het accent haalt in beide modi minstens 4,5:1 voor links en randen', () => {
  const kleuren = ['#000000', '#ffffff', '#ffff00', '#0000ff', '#1e90ff', '#22c3a6', '#e5484d', '#8b6cf0', '#202020', '#f2f2f2']
  for (const mode of ['dark', 'light']) {
    for (const c of [...kleuren, ...PALET]) {
      const r = readable(c, mode)
      assert.ok(contrast(r, KAART[mode]) >= 4.5, `${c} in ${mode} gaf ${r}`)
    }
  }
  // een kleur die al goed is, blijft ongewijzigd
  assert.equal(readable('#1e90ff', 'dark'), '#1e90ff')
  assert.equal(readable('#0b5cad', 'light'), '#0b5cad')
})

import { readFileSync } from 'node:fs'

// De vaste kleuren van beide modi (app.css): tekst, links, code en statuskleuren minstens 4,5:1 tegen de kaart en de
// vlakken (tabelkoppen, logpanelen).
function vars(block) {
  const out = {}
  for (const m of block.matchAll(/(--[a-z0-9-]+):\s*(#[0-9a-f]{3,6})\s*;/gi)) {
    const h = m[2].length === 4 ? '#' + [...m[2].slice(1)].map((c) => c + c).join('') : m[2]
    out[m[1]] = h.toLowerCase()
  }
  return out
}

test('huisstijl: donker en licht halten 4,5:1 voor tekst, links en statuskleuren', () => {
  const css = readFileSync(new URL('../app.css', import.meta.url), 'utf8')
  const dark = vars(/:root\s*{([^}]*)}/.exec(css)[1])
  const light = { ...dark, ...vars(/html\[data-mode=light\]\s*{([^}]*)}/.exec(css)[1]) }
  const keys = ['--text', '--text-h', '--muted', '--dim', '--link', '--code', '--ok', '--err', '--mid', '--ok-dim']
  for (const [naam, pal, vlakken] of [['donker', dark, ['#101010', dark['--surface']]],
    ['licht', light, ['#ffffff', light['--surface'], light['--surface-2']]]]) {
    for (const k of keys) {
      for (const bg of vlakken) {
        assert.ok(contrast(pal[k], bg) >= 4.5, `${naam}: ${k} ${pal[k]} op ${bg} = ${contrast(pal[k], bg).toFixed(2)}`)
      }
    }
  }
  // knoptekst op de gewone knop
  assert.ok(contrast(light['--btn-text'], light['--btn']) >= 4.5)
})
