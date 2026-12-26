// Nimmt je Produkt 8 Winkel (0..315°, 45°-Schritte) in der Modellprüfung auf.
// Aufruf: node capture_turntable.mjs BASE_URL OUTDIR id1 [id2 ...]   (BASE_URL z. B. http://localhost:5173)
// Ausgabe: OUTDIR/<id>/w000.png ... w315.png und OUTDIR/<id>/konsole.json (Fehler der Browserkonsole)
import { createRequire } from 'node:module'
// Playwright aus dem Projekt (Arbeitsverzeichnis) laden, global installiertes als Rückfall
const req = createRequire(process.cwd() + '/')
const { chromium } = req(req.resolve('playwright', { paths: [process.cwd(), '/opt/node22/lib/node_modules', '/usr/lib/node_modules', '/usr/local/lib/node_modules'] }))
import { mkdirSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'

const [base, out, ...ids] = process.argv.slice(2)
if (!base || !out || ids.length === 0) {
  console.error('Aufruf: node capture_turntable.mjs BASE_URL OUTDIR id ...')
  process.exit(2)
}
const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] })
let failed = 0
for (const id of ids) {
  const page = await browser.newPage({ viewport: { width: 700, height: 900 }, deviceScaleFactor: 1 })
  const errors = []
  page.on('console', (m) => m.type() === 'error' && errors.push(m.text()))
  page.on('pageerror', (e) => errors.push(String(e)))
  await page.goto(`${base}/qa.html?id=${encodeURIComponent(id)}`)
  try {
    await page.waitForFunction(() => window.__qaReady === true, null, { timeout: 90000 })
  } catch {
    console.error(`${id}: nicht bereit`, errors.slice(0, 3))
    failed++
    await page.close()
    continue
  }
  const dir = join(out, id)
  mkdirSync(dir, { recursive: true })
  for (let a = 0; a < 360; a += 45) {
    await page.evaluate((d) => window.__qaAngle(d), a)
    await page.evaluate(() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(() => requestAnimationFrame(r)))))
    await page.screenshot({ path: join(dir, `w${String(a).padStart(3, '0')}.png`) })
  }
  // Kopfbedeckungen zusätzlich von unten vorne (Unterschirm, Schweißband, Innenseite)
  if ((await page.evaluate(() => window.__qaKind)) === 'cap') {
    await page.evaluate(() => { window.__qaAngle(0); window.__qaTilt(-62) })
    await page.evaluate(() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(() => requestAnimationFrame(r)))))
    await page.screenshot({ path: join(dir, 'u000.png') })
    await page.evaluate(() => window.__qaTilt(0))
  }
  writeFileSync(join(dir, 'konsole.json'), JSON.stringify(errors, null, 1))
  console.log(`${id}: 8 Winkel, Konsolenfehler: ${errors.length}`)
  if (errors.length) failed++
  await page.close()
}
await browser.close()
process.exit(failed ? 1 : 0)
