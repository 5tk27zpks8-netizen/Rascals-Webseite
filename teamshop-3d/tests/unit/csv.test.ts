import { describe, expect, it } from 'vitest'
import { parsePrice, parsePriceCsv, parseSizes } from '../../src/data/csv'

describe('parsePrice', () => {
  it('liest deutsche und englische Schreibweise in Cent', () => {
    expect(parsePrice('49,90')).toBe(4990)
    expect(parsePrice('49.9')).toBe(4990)
    expect(parsePrice('49')).toBe(4900)
    expect(parsePrice(' 7,05 ')).toBe(705)
  })
  it('leeres Feld heißt: kein Preis', () => {
    expect(parsePrice('')).toBeNull()
    expect(parsePrice('   ')).toBeNull()
  })
  it('wirft bei unlesbarem Preis', () => {
    expect(() => parsePrice('ca. 50')).toThrow()
    expect(() => parsePrice('49,999')).toThrow()
  })
})

describe('parseSizes', () => {
  it('trennt an senkrechten Strichen', () => {
    expect(parseSizes('S | M|L ')).toEqual(['S', 'M', 'L'])
  })
  it('leer bleibt leer', () => {
    expect(parseSizes('')).toBeNull()
  })
})

describe('parsePriceCsv', () => {
  const head = 'id;folie;name;artikelnummer;preis_eur;groessen'
  it('liest Zeilen mit BOM und CRLF', () => {
    const rows = parsePriceCsv(`\uFEFF${head}\r\nhoodie-a;7;Hoodie;AM001;49,90;S|M\r\ncap-b;39;Cap;;;\r\n`)
    expect(rows).toEqual([
      { id: 'hoodie-a', slide: 7, name: 'Hoodie', articleNo: 'AM001', priceCents: 4990, sizes: ['S', 'M'] },
      { id: 'cap-b', slide: 39, name: 'Cap', articleNo: null, priceCents: null, sizes: null },
    ])
  })
  it('prüft die Kopfzeile', () => {
    expect(() => parsePriceCsv('id;name\nx;y')).toThrow(/Kopfzeile/)
  })
  it('meldet doppelte ids und unlesbare Preise mit Zeilennummer', () => {
    expect(() => parsePriceCsv(`${head}\na;1;A;;;\na;2;B;;;`)).toThrow(/Zeile 3.*doppelt/)
    expect(() => parsePriceCsv(`${head}\na;1;A;;zehn;`)).toThrow(/Zeile 2.*Preis/)
  })
})
