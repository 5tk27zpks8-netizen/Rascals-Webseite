import type { CatalogProduct } from '../../data/catalog'

/** Nächstes/vorheriges Teil an der Stange (läuft am Ende nicht über, sondern bleibt stehen). */
export function nachbar(items: CatalogProduct[], id: string, dir: 1 | -1): string | null {
  const i = items.findIndex((p) => p.id === id)
  if (i < 0) return null
  const j = i + dir
  return j >= 0 && j < items.length ? items[j]!.id : null
}
