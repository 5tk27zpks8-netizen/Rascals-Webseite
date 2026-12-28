// Misst die Bildrate einer Seite: rAF-Zeitstempel über N Sekunden, optional mit Interaktion.
// Aufruf: node fps.mjs URL [sekunden=5] [breite=1440] [hoehe=900] [--gpu]
import { createRequire } from 'node:module'
// Playwright aus dem Projekt (Arbeitsverzeichnis) laden, global installiertes als Rückfall
const req = createRequire(process.cwd() + '/')
const { chromium } = req(req.resolve('playwright', { paths: [process.cwd(), '/opt/node22/lib/node_modules', '/usr/lib/node_modules', '/usr/local/lib/node_modules'] }))
const [url, secs = '5', w = '1440', h = '900'] = process.argv.slice(2)
const gpu = process.argv.includes('--gpu')
const browser = await chromium.launch({ args: gpu ? ['--enable-gpu', '--ignore-gpu-blocklist'] : ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] })
const page = await browser.newPage({ viewport: { width: Number(w), height: Number(h) } })
const errors = []
page.on('console', (m) => m.type() === 'error' && errors.push(m.text()))
page.on('pageerror', (e) => errors.push(String(e)))
await page.goto(url, { waitUntil: 'networkidle' })
await page.waitForTimeout(1500)
const r = await page.evaluate(
  (ms) =>
    new Promise((resolve) => {
      const t = []
      const start = performance.now()
      const loop = (now) => {
        t.push(now)
        if (now - start < ms) requestAnimationFrame(loop)
        else {
          const d = t.slice(1).map((v, i) => v - t[i])
          d.sort((a, b) => a - b)
          resolve({ frames: t.length, fps: (t.length - 1) / ((t[t.length - 1] - t[0]) / 1000), p95ms: d[Math.floor(d.length * 0.95)] })
        }
      }
      requestAnimationFrame(loop)
    }),
  Number(secs) * 1000,
)
console.log(JSON.stringify({ url, viewport: `${w}x${h}`, renderer: gpu ? 'gpu' : 'swiftshader (Software)', ...r, fps: Math.round(r.fps * 10) / 10, konsolenfehler: errors }))
await browser.close()
