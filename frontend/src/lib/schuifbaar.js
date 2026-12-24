// Brede tabellen in een venster schuiven op een smal scherm zijwaarts (app.css, G7). Met het toetsenbord kan dat alleen
// als de tabel zelf focus kan krijgen: Chrome en Firefox regelen dat, Safari niet. Deze action zet tabindex="0" op wat
// echt te breed is, en haalt het weer weg als het past (anders kom je met Tab langs tabellen waar niets te schuiven is).

// Wat schuift er voor deze tabel: zijzelf, of het vak errond.
export function schuiver(tabel, venster, stijl = (el) => getComputedStyle(el).overflowX) {
  for (let el = tabel; el && el !== venster; el = el.parentElement) {
    if (el.scrollWidth > el.clientWidth + 1 && /^(auto|scroll)$/.test(stijl(el))) return el
  }
  return null
}

export function schuifbaar(venster) {
  let gezet = new Set()
  let wacht = 0

  function kijk() {
    wacht = 0
    const nu = new Set()
    for (const tabel of venster.querySelectorAll('table, .tbl')) {
      const el = schuiver(tabel, venster)
      if (el && (gezet.has(el) || !el.hasAttribute('tabindex'))) nu.add(el)
    }
    for (const el of gezet) if (!nu.has(el)) el.removeAttribute('tabindex')
    for (const el of nu) if (!gezet.has(el)) el.setAttribute('tabindex', '0')
    gezet = nu
  }
  const straks = () => { wacht ||= requestAnimationFrame(kijk) }

  const inhoud = new MutationObserver(straks)
  inhoud.observe(venster, { childList: true, subtree: true })
  const maat = new ResizeObserver(straks)
  maat.observe(venster)
  straks()
  return { destroy() { inhoud.disconnect(); maat.disconnect(); cancelAnimationFrame(wacht) } }
}
