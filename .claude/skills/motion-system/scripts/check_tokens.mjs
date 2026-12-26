// Prüft src/motion/tokens.ts gegen die Sollwerte (spec.json) und sucht im Code nach fest verdrahteten Dauern.
// Aufruf aus teamshop-3d/: node ../.claude/skills/motion-system/scripts/check_tokens.mjs
import { readFileSync, readdirSync, statSync } from 'node:fs'
import { join, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'

const here = dirname(fileURLToPath(import.meta.url))
const spec = JSON.parse(readFileSync(join(here, 'spec.json'), 'utf8'))
const src = readFileSync('src/motion/tokens.ts', 'utf8')
let fail = 0
for (const [name, want] of Object.entries(spec)) {
  if (name.startsWith('_')) continue
  const m = src.match(new RegExp(`${name}:\\s*\\{([^}]*)\\}`))
  if (!m) {
    console.log(`FEHLT  ${name}`)
    fail++
    continue
  }
  const body = m[1]
  const dur = Number(body.match(/duration:\s*([\d.]+)/)?.[1])
  const ease = body.match(/ease:\s*'([^']+)'/)?.[1]
  const okD = Math.abs(dur - want.duration) < 1e-9
  const okE = ease === want.ease
  const extra = ['startAt', 'stagger'].filter((k) => k in want).map((k) => Number(body.match(new RegExp(`${k}:\\s*([\\d.]+)`))?.[1]) === want[k])
  const ok = okD && okE && extra.every(Boolean)
  if (!ok) fail++
  console.log(`${ok ? 'OK   ' : 'FALSCH'} ${name.padEnd(15)} ${dur}s ${ease}  (Soll ${want.duration}s ${want.ease}) – ${want.was}`)
}
// Fest verdrahtete Dauern in Modulen (duration: 0.x außerhalb von tokens.ts) melden
const hard = []
const walk = (d) => {
  for (const f of readdirSync(d)) {
    const p = join(d, f)
    if (statSync(p).isDirectory()) walk(p)
    else if (/\.(ts|tsx)$/.test(f) && !p.endsWith('motion/tokens.ts')) {
      readFileSync(p, 'utf8').split('\n').forEach((line, i) => {
        if (/duration:\s*\d*\.\d+/.test(line) && !/token|motion\./.test(line)) hard.push(`${p}:${i + 1}: ${line.trim()}`)
      })
    }
  }
}
walk('src')
if (hard.length) {
  console.log(`\nHinweis: ${hard.length} feste Dauer(n) außerhalb der Tokens:`)
  hard.slice(0, 20).forEach((h) => console.log('  ' + h))
}
console.log(fail ? `\n${fail} Abweichung(en)` : '\nAlle Motion-Tokens entsprechen §6.')
process.exit(fail ? 1 : 0)
