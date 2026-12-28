import type { CatalogProduct } from '../../data/catalog'

/** Kurzer Farbname aus dem Produktnamen/der Beschreibung (nur Wörter, die dort vorkommen). */
export function farbname(p: CatalogProduct): string {
  const farben = ['Navy', 'Schwarz', 'Weiß', 'Rot', 'Grau', 'Sand', 'Creme', 'Blau', 'Beige', 'Grün', 'Natur', 'Anthrazit', 'Hellgrau']
  const text = `${p.name} ${p.description}`
  return farben.find((f) => text.includes(f)) ?? p.name.split(' ').slice(-1)[0]!
}

/** Etikettname einer Variante: die Farbe, oder – wenn sich die Varianten nur im Motiv unterscheiden – das Motiv aus der Kennung. */
export function variantenName(p: CatalogProduct, varianten: CatalogProduct[]): string {
  const f = farbname(p)
  if (varianten.filter((v) => farbname(v) === f).length <= 1) return f
  const teil = p.id.split('-').slice(-1)[0]!
  return teil.charAt(0).toUpperCase() + teil.slice(1)
}
