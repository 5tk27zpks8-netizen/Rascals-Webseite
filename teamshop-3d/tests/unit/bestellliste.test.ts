import { beforeEach, describe, expect, it } from 'vitest'
import { toCsv, totalCents, useOrderList, type OrderItem } from '../../src/store/orderList'
import { formatPrice } from '../../src/lib/format'

const item = (o: Partial<OrderItem> = {}): OrderItem => ({
  productId: 'hoodie-navy-college',
  name: 'Hoodie',
  articleNo: 'AM001',
  size: 'M',
  qty: 1,
  priceCents: 4990,
  ...o,
})

describe('Bestellliste', () => {
  beforeEach(() => useOrderList.getState().clear())

  it('fasst gleiche Größe zusammen und trennt verschiedene', () => {
    const { add } = useOrderList.getState()
    add(item(), 2)
    add(item(), 3)
    add(item({ size: 'L' }))
    const items = useOrderList.getState().items
    expect(items).toHaveLength(2)
    expect(items[0]!.qty).toBe(5)
    expect(items[1]!.size).toBe('L')
  })

  it('begrenzt die Menge auf 1 bis 99 und entfernt bei 0', () => {
    const s = useOrderList.getState()
    s.add(item(), 500)
    expect(useOrderList.getState().items[0]!.qty).toBe(99)
    s.setQty('hoodie-navy-college', 'M', 0)
    expect(useOrderList.getState().items).toHaveLength(0)
  })

  it('Summe nur, wenn jede Position einen Preis hat', () => {
    expect(totalCents([item({ qty: 2 }), item({ priceCents: 1500 })])).toBe(11480)
    expect(totalCents([item(), item({ priceCents: null })])).toBeNull()
  })

  it('CSV mit BOM, Semikolon und Excel-tauglichem Escaping', () => {
    const csv = toCsv([item({ name: 'Hoodie "College"; Navy', qty: 2 }), item({ priceCents: null, articleNo: null, size: null })])
    expect(csv.startsWith('\uFEFFProdukt;Artikelnummer;Größe;Menge;Einzelpreis\r\n')).toBe(true)
    expect(csv).toContain('"Hoodie ""College""; Navy";AM001;M;2;49,90\r\n')
    expect(csv).toContain('Hoodie;;;1;\r\n')
  })

  it('Preise werden deutsch formatiert', () => {
    expect(formatPrice(4990)).toBe('49,90 €')
    expect(formatPrice(123456)).toBe('1.234,56 €')
  })
})
