import { test } from 'node:test'
import assert from 'node:assert/strict'
import { mkdirSync, mkdtempSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { buildId } from '../../scripts/buildid.mjs'

function build(files) {
  const dir = mkdtempSync(join(tmpdir(), 'buildid-'))
  for (const [name, body] of Object.entries(files)) {
    mkdirSync(join(dir, name, '..'), { recursive: true })
    writeFileSync(join(dir, name), body)
  }
  return dir
}

const SRC = { 'index.html': '<html>', 'assets/index-abc.js': 'console.log(1)', 'sw.js': "const CACHE = 'homepage-__BUILD__'" }

test('the same build gives the same id on every node', () => {
  const a = buildId(build(SRC), '0.10.2')
  assert.equal(buildId(build(SRC), '0.10.2'), a)
  assert.match(a, /^0\.10\.2-[0-9a-f]{12}$/)
})

test('sw.js itself does not count', () => {
  assert.equal(buildId(build({ ...SRC, 'sw.js': 'other' }), '1'), buildId(build(SRC), '1'))
})

test('a changed asset, file name or version gives a new id', () => {
  const base = buildId(build(SRC), '1')
  assert.notEqual(buildId(build({ ...SRC, 'assets/index-abc.js': 'console.log(2)' }), '1'), base)
  assert.notEqual(buildId(build({ ...SRC, 'assets/extra.css': '' }), '1'), base)
  assert.notEqual(buildId(build(SRC), '2'), base)
})
