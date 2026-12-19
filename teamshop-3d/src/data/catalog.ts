import raw from './products.json'
import csvText from '../../katalog/preise-und-groessen.csv?raw'
import { productsSchema, type Product } from './schema'
import { parsePriceCsv } from './csv'

export type CatalogProduct = Product & { priceCents: number | null }

/** Katalogdaten + Preise/Größen aus der CSV. Die CSV ist die einzige Quelle für Preis und Größen. */
export function buildCatalog(json: unknown, csv: string): CatalogProduct[] {
  const products = productsSchema.parse(json)
  const rows = new Map(parsePriceCsv(csv).map((r) => [r.id, r]))
  return products.map((p) => {
    const r = rows.get(p.id)
    return {
      ...p,
      priceCents: r?.priceCents ?? null,
      price: r?.priceCents != null ? r.priceCents / 100 : null,
      sizes: r?.sizes ?? null,
    }
  })
}

export const catalog: CatalogProduct[] = buildCatalog(raw, csvText)
export const byId = new Map(catalog.map((p) => [p.id, p]))

export function variantsOf(p: Product): CatalogProduct[] {
  if (!p.variantGroup) return [byId.get(p.id)!]
  return catalog.filter((q) => q.variantGroup === p.variantGroup)
}
