// Aufnahmen für Modul A (Stange) und B (Detail) an festen Zeitpunkten der Abläufe aus MOTION-SPEC.md.
// Aufruf: node capture_ab.mjs URL OUTDIR BREITE HÖHE [kategorie] [produkt]
// Speichert a1-stange … b4-zurueck.png und konsole.json (Fehler und Warnungen).
import { createRequire } from 'node:module'
import fs from 'node:fs'
import path from 'node:path'

const require = createRequire(path.join(process.cwd(), 'package.json'))
const { chromium } = require('playwright')

const [url, out, w = '1440', h = '900', kategorie = 'hoodie', produkt = 'hoodie-navy-college'] = process.argv.slice(2)
if (!url || !out) {
  console.error('Aufruf: node capture_ab.mjs URL OUTDIR BREITE HÖHE [kategorie] [produkt]')
  process.exit(2)
}
fs.mkdirSync(out, { recursive: true })
const W = Number(w)
const H = Number(h)
const mobil = W < 700

const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] })
const ctx = await browser.newContext({ viewport: { width: W, height: H }, hasTouch: mobil, isMobile: mobil, deviceScaleFactor: 1 })
const page = await ctx.newPage()
const konsole = []
page.on('console', (m) => (m.type() === 'error' || m.type() === 'warning') && konsole.push({ typ: m.type(), text: m.text() }))
page.on('pageerror', (e) => konsole.push({ typ: 'pageerror', text: e.message }))

const shot = (name) => page.screenshot({ path: path.join(out, `${name}.png`) })
const wait = (ms) => page.waitForTimeout(ms)
// Software-Renderer ist langsam: Wartezeiten großzügig, Zwischenbilder über GSAP-Zeitlupe
const slow = (f) => page.evaluate((f) => (window.__gsapTimeScale = f), f)

await page.goto(`${url}/?kategorie=${kategorie}`)
await page.waitForFunction(() => document.querySelector('canvas'), null, { timeout: 30000 })
await wait(9000)
await shot('a1-stange')
// Gewünschtes Teil in die Mitte holen (vor Hover und Klick)
const gefunden = await page.evaluate((id) => window.__stangeZeige?.(id) ?? false, produkt)
if (!gefunden) console.error(`Hinweis: ${produkt} nicht in Kategorie ${kategorie}, es öffnet das mittlere Teil`)
await wait(1500)

// Hover: auf das gewünschte Teil (sonst Bildmitte), etwas unter der Stange
const punkt = await page.evaluate((id) => window.__stangePunkt?.(id) ?? null, produkt)
const hx = punkt ? Math.round(punkt.x) : W / 2
const hy = mobil ? H * 0.38 : H * 0.42
if (!mobil) {
  await page.mouse.move(hx, hy)
  await wait(1500)
}
await shot('a2-hover')

// Klick → Flug (Zwischenbild bei ~40 %)
await slow(0.15)
if (mobil) await page.touchscreen.tap(hx, hy)
else await page.mouse.click(hx, hy)
// Flug 0,75 s: bei 0,15facher Zeit sind 2,5 s ≈ 50 % des Flugs, weitere 0,7 s ≈ 65 %
await wait(2500)
// Zeit anhalten, damit das Zwischenbild nicht während des langsamen Screenshots weiterläuft
await slow(0)
await shot('a3-flug')
await slow(0.15)
await wait(700)
await slow(0)
await shot('a3-flug-65')
await slow(1)
await wait(5000)
await shot('a4-detail')

// Rücken
const back = page.getByRole('button', { name: 'Back' })
if (await back.isVisible()) {
  await back.click()
  await wait(3000)
  await shot('a5-ruecken')
  await page.getByRole('button', { name: 'Front' }).click()
  await wait(2500)
}

// B: Farbetikett anklicken (Farbwechsel), Zwischenbild
// Etiketten schwingen nach dem Einblenden noch: warten, bis die Lage ruhig ist
let etikett = await page.evaluate(() => window.__etiketten?.() ?? null)
for (let k = 0; etikett && k < 10; k++) {
  await wait(400)
  const neu = await page.evaluate(() => window.__etiketten?.() ?? null)
  const ruhig = neu && Math.hypot(neu.x - etikett.x, neu.y - etikett.y) < 1.5
  etikett = neu
  if (ruhig) break
}
if (etikett) {
  await slow(0.15)
  await page.mouse.click(etikett.x, etikett.y)
  await wait(1500)
  await slow(0)
  await shot('b1-farbwechsel')
  await slow(1)
  await wait(4000)
  await shot('b2-neue-farbe')
  console.log(`Farbwechsel: Etikett bei ${Math.round(etikett.x)},${Math.round(etikett.y)} → Adresse ${new URL(page.url()).pathname}`)
}

// B: nächstes Teil (Pfeil)
await slow(0.2)
await page.keyboard.press('ArrowRight')
await wait(1500)
await slow(0)
await shot('b3-wechsel')
await slow(1)
await wait(5000)
await shot('b3-weiter')

// Schließen (Esc) → Rückflug, Zwischenbild bei gut der Hälfte (Drehung ins Profil läuft schon)
await slow(0.15)
await page.keyboard.press('Escape')
await wait(4000)
await slow(0)
await shot('b4-rueckflug')
await slow(1)
await wait(5000)
await shot('b4-zurueck')

// Ziehen der Stange mit Trägheit
await page.mouse.move(W * 0.7, hy)
await page.mouse.down()
for (let i = 1; i <= 10; i++) await page.mouse.move(W * 0.7 - i * W * 0.04, hy, { steps: 2 })
await page.mouse.up()
await wait(400)
await shot('a6-ziehen')

fs.writeFileSync(path.join(out, 'konsole.json'), JSON.stringify(konsole, null, 1))
console.log(`${out}: ${fs.readdirSync(out).filter((f) => f.endsWith('.png')).length} Bilder, Fehler: ${konsole.filter((k) => k.typ !== 'warning').length}, Warnungen: ${konsole.filter((k) => k.typ === 'warning').length}`)
await browser.close()
