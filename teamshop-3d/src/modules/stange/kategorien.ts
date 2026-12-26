import { catalog, type CatalogProduct } from '../../data/catalog'
import { hasModel } from '../../three/Garment'

/** Kategorien der Kleiderstange. Kleine Gruppen sind zusammengelegt, damit jede Stange 8–16 Teile trägt. */
export const KATEGORIEN = [
  { id: 'hoodie', label: 'Hoodies', groups: ['hoodie'] },
  { id: 'shirt', label: 'Shirts', groups: ['shirt'] },
  { id: 'training', label: 'Training & Jacken', groups: ['training', 'jacke-hose'] },
  { id: 'kopf', label: 'Kopf & Accessoires', groups: ['kopf', 'accessoire'] },
] as const

export type KategorieId = (typeof KATEGORIEN)[number]['id']

export function kategorieVon(p: CatalogProduct): KategorieId {
  return KATEGORIEN.find((k) => (k.groups as readonly string[]).includes(p.group))!.id
}

export function istKategorie(id: string | null | undefined): id is KategorieId {
  return KATEGORIEN.some((k) => k.id === id)
}

/** Teile einer Stange in Katalogreihenfolge. Nur Teile mit fertigem 3D-Modell erscheinen. */
export function teileDerKategorie(id: KategorieId): CatalogProduct[] {
  const k = KATEGORIEN.find((x) => x.id === id)!
  return catalog.filter((p) => (k.groups as readonly string[]).includes(p.group) && hasModel(p.base))
}

export const GRUPPEN_NAME: Record<string, string> = {
  hoodie: 'Hoodies & Sweater',
  shirt: 'Shirt',
  training: 'Training',
  'jacke-hose': 'Jacke & Hose',
  kopf: 'Kopfbedeckung',
  accessoire: 'Accessoire',
}
