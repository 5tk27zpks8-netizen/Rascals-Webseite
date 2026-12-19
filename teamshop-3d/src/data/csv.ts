import { z } from 'zod'

/** Eine Zeile aus katalog/preise-und-groessen.csv (Semikolon, UTF-8). */
export interface PriceRow {
  id: string
  slide: number
  name: string
  articleNo: string | null
  priceCents: number | null
  sizes: string[] | null
}

const HEADER = ['id', 'folie', 'name', 'artikelnummer', 'preis_eur', 'groessen'] as const

const priceText = z
  .string()
  .trim()
  .regex(/^(\d{1,4})([.,]\d{1,2})?$/, 'Preis bitte als 49,90 eintragen')

/** Wandelt "49,90" / "49.9" / "49" in Cent um. */
export function parsePrice(text: string): number | null {
  const t = text.trim()
  if (t === '') return null
  const ok = priceText.parse(t)
  const [euro, cent = ''] = ok.replace(',', '.').split('.')
  return Number(euro) * 100 + Number((cent + '00').slice(0, 2))
}

export function parseSizes(text: string): string[] | null {
  const parts = text
    .split('|')
    .map((s) => s.trim())
    .filter(Boolean)
  return parts.length ? parts : null
}

export function parsePriceCsv(text: string): PriceRow[] {
  const lines = text.replace(/^\uFEFF/, '').split(/\r?\n/).filter((l) => l.trim() !== '')
  const head = lines.shift()?.split(';').map((s) => s.trim())
  if (!head || HEADER.some((h, i) => head[i] !== h)) {
    throw new Error(`CSV-Kopfzeile muss lauten: ${HEADER.join(';')}`)
  }
  const ids = new Set<string>()
  return lines.map((line, n) => {
    const c = line.split(';')
    const at = `Zeile ${n + 2}`
    const id = (c[0] ?? '').trim()
    if (!/^[a-z0-9-]+$/.test(id)) throw new Error(`${at}: ungültige id "${id}"`)
    if (ids.has(id)) throw new Error(`${at}: id "${id}" doppelt`)
    ids.add(id)
    const slide = Number(c[1])
    if (!Number.isInteger(slide)) throw new Error(`${at}: Folie fehlt`)
    let priceCents: number | null
    try {
      priceCents = parsePrice(c[4] ?? '')
    } catch {
      throw new Error(`${at}: Preis "${c[4]}" unlesbar (Beispiel 49,90)`)
    }
    return {
      id,
      slide,
      name: (c[2] ?? '').trim(),
      articleNo: (c[3] ?? '').trim() || null,
      priceCents,
      sizes: parseSizes(c[5] ?? ''),
    }
  })
}
