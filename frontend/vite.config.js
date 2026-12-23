import { readFileSync, readdirSync, writeFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { defineConfig } from 'vite'
import { svelte } from '@sveltejs/vite-plugin-svelte'
import { buildId } from './scripts/buildid.mjs'

// Welke talen elke tekst van het Engels hebben: die laden het Engels niet als terugval (src/lib/i18n.js).
const I18N = new URL('./src/lib/i18n/', import.meta.url)
const woorden = (f) => JSON.parse(readFileSync(new URL(f, I18N), 'utf8'))
const ENGELS = Object.keys(woorden('en.json'))
const VOLLEDIG = readdirSync(I18N).filter((f) => f.endsWith('.json'))
  .filter((f) => { const d = woorden(f); return ENGELS.every((k) => typeof d[k] === 'string') }).map((f) => f.slice(0, -5))

// Elke build krijgt een eigen cachenaam in de service worker (appversie + hash van de build): zo ruimt hij bij een
// update de oude bestanden op, en zie je in de browser (Application → Cache storage) welke versie er staat. Dezelfde
// broncode geeft overal dezelfde naam (zie scripts/buildid.mjs), ook op elke node van een cluster.
const APP_VERSION = JSON.parse(readFileSync(new URL('./package.json', import.meta.url), 'utf8')).version
function swVersion() {
  let outDir
  return {
    name: 'sw-version',
    apply: 'build',
    configResolved(c) { outDir = c.build.outDir },
    closeBundle() {
      const f = resolve(outDir, 'sw.js')
      writeFileSync(f, readFileSync(f, 'utf8').replace('__BUILD__', buildId(outDir, APP_VERSION)))
    },
  }
}

export default defineConfig({
  plugins: [svelte(), swVersion()],
  define: { __TALEN_VOLLEDIG__: JSON.stringify(VOLLEDIG) },
  server: {
    // Tijdens ontwikkelen: API draait lokaal op poort 8000.
    proxy: { '/api': { target: 'http://127.0.0.1:8000', ws: true } },
  },
})
