// Aufnahmen für Modul E (dunkle Bühne mit Scroll-Story) an den Zeitpunkten aus MOTION-SPEC.md.
// Aufruf: node capture_e.mjs URL OUTDIR BREITE HÖHE [produkt]
// Speichert e1-buehne … e9-ende.png und konsole.json (Fehler und Warnungen).
import { createRequire } from 'node:module'
import fs from 'node:fs'
import path from 'node:path'

const require = createRequire(path.join(process.cwd(), 'package.json'))
const { chromium } = require('playwright')

const [url, out, w = '1440', h = '900', produkt = 'sweater-grau'] = process.argv.slice(2)
if (!url || !out) {
  console.error('Aufruf: node capture_e.mjs URL OUTDIR BREITE HÖHE [produkt]')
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
const slow = (f) => page.evaluate((f) => (window.__gsapTimeScale = f), f)
const name = () => page.evaluate(() => document.querySelector('.buehne-name h1')?.textContent ?? '')
/** Scrollt auf einen Anteil der Story und wartet, bis der geglättete Wert (scrub 1) angekommen ist. */
const scrollZu = async (p) => {
  await page.evaluate((p) => window.scrollTo(0, p * (document.documentElement.scrollHeight - innerHeight)), p)
  await wait(4500)
}

await page.goto(`${url}/story`)
await page.waitForFunction(() => document.querySelector('canvas'), null, { timeout: 30000 })
await wait(10000)
await shot('e1-buehne')
console.log('Start:', await name())

// Wechsel per Pfeil: Zwischenbild bei rund 40 % (Zeit angehalten), dann Ende
await slow(0.08)
await page.click('button[aria-label="Nächstes Teil"]')
await wait(0.7 * 0.4 * 1000 / 0.08)
await slow(0)
await wait(300)
await shot('e2-wechsel')
await slow(1)
await wait(3000)
await shot('e3-neu')
console.log('Nach Pfeil:', await name())

// gewünschtes Teil für die Story
await page.evaluate((id) => window.__buehneZeige?.(id), produkt)
await wait(4000)
console.log('Story mit:', await name())

const punkte = [
  ['e4-anflug', 0.1],
  ['e5-kapitel1', 0.23],
  ['e6-kapitel2', 0.39],
  ['e7-kapitel3', 0.53],
  ['e8-schrift', 0.68],
  ['e9-ende', 1],
]
for (const [n, p] of punkte) {
  await scrollZu(p)
  await shot(n)
}
fs.writeFileSync(path.join(out, 'konsole.json'), JSON.stringify(konsole, null, 2))
console.log(`Konsole: ${konsole.filter((k) => k.typ !== 'warning').length} Fehler, ${konsole.filter((k) => k.typ === 'warning').length} Warnungen`)
await browser.close()
