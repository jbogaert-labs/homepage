import { createHash } from 'node:crypto'
import { readdirSync, readFileSync } from 'node:fs'
import { join, relative, sep } from 'node:path'

// Build id for the service worker cache name: app version plus a hash of everything the build produced (except
// sw.js itself). The same source gives the same id on every machine, so the nodes of a cluster, which each build
// the frontend themselves, serve an identical sw.js. A timestamp made every node's sw.js different, and a browser
// that reached another node saw a "new version" that was not there.
function files(dir, root = dir) {
  return readdirSync(dir, { withFileTypes: true }).flatMap((e) => {
    const p = join(dir, e.name)
    return e.isDirectory() ? files(p, root) : [relative(root, p).split(sep).join('/')]
  })
}

export function buildId(outDir, version) {
  const h = createHash('sha256')
  for (const f of files(outDir).filter((f) => f !== 'sw.js').sort()) {
    h.update(f).update('\0').update(readFileSync(join(outDir, f))).update('\0')
  }
  return `${version}-${h.digest('hex').slice(0, 12)}`
}
