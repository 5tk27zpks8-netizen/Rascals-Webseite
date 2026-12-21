import { describe, expect, it } from 'vitest'
import { kapitelInhalt, kapitelVon, namensZeilen, raumFarbe, zonenName } from '../../src/modules/buehne/inhalt'
import { slotVon, wrap } from '../../src/modules/buehne/state'
import { drehKurve, drehungBei } from '../../src/modules/buehne/StageScene'
import { catalog, byId } from '../../src/data/catalog'

describe('Bühne', () => {
  it('Kapitel folgen den Grenzen aus dem Video', () => {
    expect(kapitelVon(0)).toBe(0)
    // Text erst nach dem Anflug (≈65 %)
    expect(kapitelVon(0.1)).toBe(0)
    expect(kapitelVon(0.2)).toBe(1)
    expect(kapitelVon(0.35)).toBe(2)
    expect(kapitelVon(0.5)).toBe(3)
    expect(kapitelVon(0.65)).toBe(4)
    expect(kapitelVon(0.8)).toBe(5)
  })

  it('Ring der Teile: Abstand zur Mitte läuft über das Ende', () => {
    expect(wrap(-1, 9)).toBe(8)
    expect(slotVon(8, 0, 9)).toBe(-1)
    expect(slotVon(1, 0, 9)).toBe(1)
    expect(slotVon(0, 8.5, 9)).toBeCloseTo(0.5)
  })

  it('Kapiteltext stammt nur aus den Katalogdaten', () => {
    for (const p of catalog) {
      const [k1, k2, k3] = kapitelInhalt(p)
      expect(k1!.zeilen[0]).toBe(p.description)
      expect(k1!.titel).toBe(p.name)
      if (p.prints.length) expect(k2!.zeilen).toHaveLength(p.prints.length)
      for (const d of p.prints) expect(k2!.zeilen.join(' ')).toContain(`${d.widthCm} cm`)
      if (p.priceCents == null) expect(k3!.titel).toBe('Preis folgt')
      else expect(k3!.titel).toMatch(/€/)
    }
  })

  it('Drehung: Kapitel 2 zeigt die Seite mit dem Druck, das Ende steht wieder vorn', () => {
    const vorn = byId.get('sweater-grau')!
    const kv = drehKurve(vorn)
    expect(Math.cos(drehungBei(kv, 0.4))).toBeGreaterThan(0.8)
    expect(Math.cos(drehungBei(kv, 1))).toBeCloseTo(1)
    const hinten = byId.get('hoodie-spieler')!
    expect(Math.cos(drehungBei(drehKurve(hinten), 0.4))).toBeLessThan(-0.8)
    // nie eine reine Seitenansicht als Halt
    for (const p of [0.2, 0.4, 0.53]) expect(Math.abs(Math.cos(drehungBei(kv, p)))).toBeGreaterThan(0.3)
  })

  it('Namenszeilen und Zonen sind lesbar', () => {
    const p = byId.get('hoodie-navy-college')!
    const [a, b] = namensZeilen(p, catalog.filter((q) => q.variantGroup === p.variantGroup))
    expect(a).toBe('Hoodie')
    expect(b).toBe('College')
    expect(zonenName('ruecken-vertikal-neben')).toBe('Rücken senkrecht daneben')
    expect(zonenName('brust-links')).toBe('Brust links')
  })

  it('Raumfarbe: neutrale Teile in Navy, bunte im eigenen Ton', () => {
    expect(raumFarbe('#101524')).toMatch(/^hsl\(2\d\d /)
    expect(raumFarbe('#131313')).toBe('#262b5c')
    expect(raumFarbe('#9e210f')).toMatch(/^hsl\(\d /)
  })
})
