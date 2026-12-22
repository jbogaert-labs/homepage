// Tests voor de vertaalbestanden (i18n/*.json) en translate(): npm test.
import assert from 'node:assert/strict'
import { readdirSync, readFileSync } from 'node:fs'
import { test } from 'node:test'
import { translate } from './i18n.js'

const dir = new URL('./i18n/', import.meta.url)
const files = readdirSync(dir).filter((f) => f.endsWith('.json'))
const load = (f) => JSON.parse(readFileSync(new URL(f, dir), 'utf8'))
const vars = (s) => [...s.matchAll(/\{(\w+)\}/g)].map((m) => m[1]).sort().join(',')

test('elke taal heeft dezelfde sleutels als Engels, met dezelfde variabelen', () => {
  const en = load('en.json')
  assert.ok(files.includes('nl.json'))
  for (const f of files) {
    assert.match(f, /^[a-z]{2,3}\.json$/)
    const d = load(f)
    assert.equal(typeof d._naam, 'string', `${f}: _naam ontbreekt`)
    assert.deepEqual(Object.keys(d).sort(), Object.keys(en).sort(), `${f}: andere sleutels dan en.json`)
    for (const [k, v] of Object.entries(d)) {
      assert.equal(typeof v, 'string', `${f} ${k}`)
      assert.ok(v.trim(), `${f} ${k} is leeg`)
      assert.equal(vars(v), vars(en[k]), `${f} ${k}: andere {variabelen} dan in en.json`)
    }
  }
})

test('translate: taal, dan Engels, dan de sleutel; variabelen invullen', () => {
  const nl = { a: 'Bijwerken naar {tag}' }
  const en = { a: 'Update to {tag}', b: 'Only English' }
  assert.equal(translate(nl, en, 'a', { tag: 'v1.2.0' }), 'Bijwerken naar v1.2.0')
  assert.equal(translate(nl, en, 'b'), 'Only English')
  assert.equal(translate(nl, en, 'c'), 'c')
  assert.equal(translate(nl, en, 'a'), 'Bijwerken naar {tag}')
  assert.equal(translate(nl, en, 'a', { andere: 1 }), 'Bijwerken naar {tag}')
})

test('elke sleutel die in de code staat, bestaat', () => {
  const en = load('en.json')
  const src = new URL('./', import.meta.url)
  for (const f of readdirSync(src).filter((x) => x.endsWith('.svelte') || x.endsWith('.js'))) {
    const text = readFileSync(new URL(f, src), 'utf8')
    for (const m of text.matchAll(/\bt\('([a-z]+\.[a-z0-9_.]+)'/g)) assert.ok(m[1] in en, `${f}: ${m[1]} staat niet in en.json`)
  }
})

test('elk venster en menu heeft een naam (en uitleg) in elke taal', async () => {
  const { WINDOWS, MENUS } = await import('./windows.js')
  for (const f of files) {
    const d = load(f)
    const missing = [
      ...WINDOWS.flatMap((w) => [`win.${w.id}`, ...(w.hint ? [`win.${w.id}.hint`] : [])]),
      ...MENUS.flatMap((m) => [`menu.${m.id}`, `menu.${m.id}.hint`]),
    ].filter((k) => !(k in d))
    assert.deepEqual(missing, [], `${f}: ontbrekende sleutels`)
  }
})

// Client-apps-bundel 14/12: welke vensters hun tekst nog vast in het Nederlands hebben. Deze lijst mag alleen krimpen:
// een nieuw venster gebruikt t() vanaf het begin. Vertaal je er een, haal het dan hier weg.
// Alleen nog vensters zonder eigen tekst (Card, Lazy, WindowHost, RestoreTestWindow).
const NOG_TE_VERTALEN = 4

test('vensters zonder vertaling: de lijst groeit niet', () => {
  const src = new URL('./', import.meta.url)
  const todo = readdirSync(src).filter((x) => x.endsWith('.svelte'))
    .filter((x) => !/\bt\('/.test(readFileSync(new URL(x, src), 'utf8')))
  assert.ok(todo.length <= NOG_TE_VERTALEN,
    `${todo.length} vensters zonder t() (max ${NOG_TE_VERTALEN}); een nieuw venster moet t() gebruiken:\n${todo.join(', ')}`)
})

test('tHtml escapet variabelen, de opmaak van de vertaling blijft', async () => {
  const { useDict, tHtml, escHtml } = await import('./i18n.js')
  useDict('en', { 'x.a': 'If <b>{naam}</b> fails' })
  assert.equal(tHtml('x.a', { naam: '<img src=x onerror=alert(1)>' }), 'If <b>&lt;img src=x onerror=alert(1)&gt;</b> fails')
  assert.equal(escHtml(`a&b"'`), 'a&amp;b&quot;&#39;')
})

test('geen {@html t(...)} met variabelen: altijd tHtml (CONTRIBUTING.md)', async () => {
  const { readdirSync, readFileSync } = await import('node:fs')
  const dir = new URL('.', import.meta.url)
  const bad = []
  for (const f of readdirSync(dir).filter((x) => x.endsWith('.svelte'))) {
    const src = readFileSync(new URL(f, dir), 'utf8')
    for (const m of src.matchAll(/\{@html t\('[^']*', \{/g)) bad.push(`${f}: ${m[0]}`)
  }
  assert.deepEqual(bad, [])
})

// Bug audit 22/12: vaste Nederlandse tekst in de opmaak, in knoppen van een bevestiging of in een melding bleef
// Nederlands in de Engelse versie. Alles wat de gebruiker leest, gaat door t().
const NL_WOORD = new RegExp('\\b(van|het|een|niet|geen|niets|voor|naar|met|bij|nog|wordt|zijn|ook|opslaan|bewaard|leeg|' +
  'terug|afmelden|opruimen|uitvoeren|onderhoud|piek|veld|kolom|tegel|formulier|methode|hoeveel|tekst|wachtwoord|' +
  'gebruiker|alle|andere|nieuwe?|kies|toevoegen|wissen|verwijderen|bewerken|sluiten|klaar|bezig|fout|opnieuw|' +
  'instellingen|beveiliging|meldingen?|opslag|bewaren|terugzetten|onderbroken|vernieuwen|zoeken)\\b', 'i')

// Een stuk bron zonder alles van open tot en met sluit (opmerkingen, stijl, script). Alleen om bronbestanden van de
// app te lezen in deze test, geen filter voor HTML van buitenaf.
function cut(text, open, close) {
  let out = ''
  let i = 0
  for (;;) {
    const a = text.indexOf(open, i)
    if (a < 0) return out + text.slice(i)
    const b = text.indexOf(close, a)
    out += text.slice(i, a)
    if (b < 0) return out
    i = b + close.length
  }
}

test('geen vaste Nederlandse tekst buiten t() in de vensters', () => {
  const src = new URL('./', import.meta.url)
  const hits = []
  for (const f of readdirSync(src).filter((x) => x.endsWith('.svelte'))) {
    const s = cut(cut(readFileSync(new URL(f, src), 'utf8'), '<!--', '-->'), '<style', '</style>')
    const markup = cut(s, '<script', '</script>')
    for (const m of markup.matchAll(/>([^<>{}]+)</g)) if (NL_WOORD.test(m[1].trim())) hits.push(`${f}: ${m[1].trim()}`)
    const literal = /\b(?:ok|cancel|title|placeholder|label|msg|err|error|status|note|hint)\s*[:=]\s*'([^'$]+)'/g
    for (const m of s.matchAll(literal)) if (NL_WOORD.test(m[1])) hits.push(`${f}: '${m[1]}'`)
    for (const m of s.matchAll(/\b(?:ask|askText|toast)\(\s*['`]([^'`$]+)['`]/g)) {
      if (NL_WOORD.test(m[1])) hits.push(`${f}: '${m[1]}'`)
    }
  }
  assert.deepEqual(hits, [])
})
