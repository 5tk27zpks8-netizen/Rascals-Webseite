import { create } from 'zustand'
import { persist, createJSONStorage } from 'zustand/middleware'

export interface OrderItem {
  productId: string
  name: string
  articleNo: string | null
  size: string | null
  qty: number
  priceCents: number | null
}

interface OrderState {
  items: OrderItem[]
  add: (item: Omit<OrderItem, 'qty'>, qty?: number) => void
  setQty: (productId: string, size: string | null, qty: number) => void
  remove: (productId: string, size: string | null) => void
  clear: () => void
}

const same = (a: OrderItem, id: string, size: string | null) => a.productId === id && a.size === size

export const useOrderList = create<OrderState>()(
  persist(
    (set) => ({
      items: [],
      add: (item, qty = 1) =>
        set((s) => {
          const found = s.items.find((i) => same(i, item.productId, item.size))
          if (found) return { items: s.items.map((i) => (i === found ? { ...i, qty: Math.min(99, i.qty + qty) } : i)) }
          return { items: [...s.items, { ...item, qty: Math.max(1, Math.min(99, qty)) }] }
        }),
      setQty: (id, size, qty) =>
        set((s) => ({
          items: qty <= 0 ? s.items.filter((i) => !same(i, id, size)) : s.items.map((i) => (same(i, id, size) ? { ...i, qty: Math.min(99, qty) } : i)),
        })),
      remove: (id, size) => set((s) => ({ items: s.items.filter((i) => !same(i, id, size)) })),
      clear: () => set({ items: [] }),
    }),
    { name: 'rascals-bestellliste', storage: createJSONStorage(() => localStorage), version: 1 },
  ),
)

/** Summe in Cent, nur wenn alle Positionen einen Preis haben. */
export function totalCents(items: OrderItem[]): number | null {
  let sum = 0
  for (const i of items) {
    if (i.priceCents == null) return null
    sum += i.priceCents * i.qty
  }
  return sum
}

/** CSV für den Vereinsvorstand (Semikolon, Excel-tauglich, mit BOM). */
export function toCsv(items: OrderItem[]): string {
  const esc = (v: string) => (/[;"\n]/.test(v) ? `"${v.replace(/"/g, '""')}"` : v)
  const rows = [['Produkt', 'Artikelnummer', 'Größe', 'Menge', 'Einzelpreis'].join(';')]
  for (const i of items) {
    rows.push(
      [esc(i.name), esc(i.articleNo ?? ''), esc(i.size ?? ''), String(i.qty), i.priceCents == null ? '' : (i.priceCents / 100).toFixed(2).replace('.', ',')].join(';'),
    )
  }
  return '\uFEFF' + rows.join('\r\n') + '\r\n'
}
