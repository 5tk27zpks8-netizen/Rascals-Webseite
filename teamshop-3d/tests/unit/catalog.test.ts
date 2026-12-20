import { describe, expect, it } from 'vitest'
import raw from '../../src/data/products.json'
import bases from '../../src/data/bases.json'
import motive from '../../src/data/motive.json'
import csvText from '../../katalog/preise-und-groessen.csv?raw'
import { productsSchema } from '../../src/data/schema'
import { buildCatalog } from '../../src/data/catalog'
import { parsePriceCsv } from '../../src/data/csv'

const head = 'id;folie;name;artikelnummer;preis_eur;groessen'

describe('Katalogdaten', () => {
  it('products.json hat alle 55 Katalogprodukte und besteht die Zod-Prüfung', () => {
    const list = productsSchema.parse(raw)
    expect(list).toHaveLength(55)
  })

  it('jede Druckzone gibt es im Grundmodell des Produkts', () => {
    const fehlt: string[] = []
    const b = bases as Record<string, { zones?: Record<string, unknown> }>
    for (const p of productsSchema.parse(raw)) {
      const zones = b[p.base]?.zones
      if (!zones) continue // Grundmodell noch nicht gebaut: wird in der Modellprüfung gezählt
      for (const pr of p.prints) if (!(pr.zone in zones)) fehlt.push(`${p.id}:${pr.zone}`)
    }
    expect(fehlt).toEqual([])
  })

  it('jedes Motiv ist in motive.json beschrieben', () => {
    const known = new Set(Object.keys(motive as Record<string, unknown>))
    const fehlt = productsSchema
      .parse(raw)
      .flatMap((p) => p.prints.map((pr) => pr.motif))
      .filter((m) => !known.has(m))
    expect(fehlt).toEqual([])
  })

  it('die mitgelieferte CSV ist lesbar und nennt nur bekannte Produkte', () => {
    const ids = new Set(productsSchema.parse(raw).map((p) => p.id))
    for (const r of parsePriceCsv(csvText)) expect(ids.has(r.id)).toBe(true)
  })
})

describe('buildCatalog', () => {
  it('Preis und Größen kommen nur aus der CSV', () => {
    const list = productsSchema.parse(raw)
    const first = list[0]!
    const csv = `${head}\n${first.id};${first.slide};${first.name};;29,50;S|M|L\n`
    const cat = buildCatalog(raw, csv)
    const a = cat.find((p) => p.id === first.id)!
    expect(a.priceCents).toBe(2950)
    expect(a.price).toBe(29.5)
    expect(a.sizes).toEqual(['S', 'M', 'L'])
    // ohne CSV-Zeile gibt es keinen Preis, auch wenn die JSON einen hätte
    const json = list.map((p) => ({ ...p, price: 99, sizes: ['XL'] }))
    const leer = buildCatalog(json, `${head}\n`)
    expect(leer.every((p) => p.price === null && p.priceCents === null && p.sizes === null)).toBe(true)
  })

  it('lehnt doppelte ids ab', () => {
    const list = productsSchema.parse(raw)
    const kaputt = [...list.slice(0, 54), { ...list[54]!, id: list[0]!.id }]
    expect(() => productsSchema.parse(kaputt)).toThrow(/doppelte id/)
  })
})
