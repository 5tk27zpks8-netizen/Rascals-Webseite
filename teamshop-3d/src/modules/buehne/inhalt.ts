import type { CatalogProduct } from '../../data/catalog'
import { GRUPPEN_NAME } from '../stange/kategorien'
import { farbname, variantenName } from '../stange/farben'

/** Grenzen der Scroll-Story (Anteil 0..1), gemessen in Video 00-14-18: Kapitel bei 25/50/75 %, dann Schriftzug, dann dunkel. */
export const KAPITEL_GRENZEN = [0.04, 0.25, 0.5, 0.75, 0.9] as const

/** 0 = Bühne, 1–3 = Textkapitel, 4 = großer Schriftzug, 5 = Rückweg ins Dunkle */
export function kapitelVon(p: number): number {
  let k = 0
  for (const g of KAPITEL_GRENZEN) if (p >= g) k++
  return k
}

/** Zwei Namenszeilen unter dem mittleren Teil: Produktname und Farbe bzw. Motiv der Variante. */
export function namensZeilen(p: CatalogProduct, varianten: CatalogProduct[]): [string, string] {
  const zweite = varianten.length > 1 ? variantenName(p, varianten) : farbname(p)
  if (zweite && zweite.toLowerCase() !== p.name.toLowerCase()) return [p.name, zweite]
  const worte = p.name.split(' ')
  if (worte.length > 1) return [worte.slice(0, -1).join(' '), worte[worte.length - 1]!]
  return [p.name, GRUPPEN_NAME[p.group] ?? '']
}

const WORT: Record<string, string> = {
  brust: 'Brust',
  ruecken: 'Rücken',
  nacken: 'Nacken',
  aermel: 'Ärmel',
  mund: 'Mund',
  front: 'Front',
  seite: 'Seite',
  mitte: 'Mitte',
  links: 'links',
  rechts: 'rechts',
  oben: 'oben',
  unten: 'unten',
  vertikal: 'senkrecht',
  neben: 'daneben',
  schirm: 'Schirm',
}

/** Lesbarer Name einer Druckzone aus products.json (z. B. ruecken-vertikal → Rücken senkrecht). */
export function zonenName(zone: string): string {
  return zone
    .split('-')
    .map((w, i) => WORT[w] ?? (i === 0 ? w.charAt(0).toUpperCase() + w.slice(1) : w))
    .join(' ')
}

const TECHNIK: Record<string, string> = { druck: 'Druck', stick: 'Stick', patch: 'Patch' }

export interface Kapitel {
  marke: string
  titel: string
  zeilen: string[]
}

function preis(cents: number): string {
  return new Intl.NumberFormat('de-DE', { style: 'currency', currency: 'EUR' }).format(cents / 100)
}

/** Text der drei Kapitel – ausschließlich aus den Katalogdaten (Beschreibung, Motive, Preis/Größen aus der CSV). */
export function kapitelInhalt(p: CatalogProduct): Kapitel[] {
  const techniken = [...new Set(p.prints.map((d) => TECHNIK[d.technique] ?? d.technique))]
  return [
    {
      marke: p.articleNo ? `Art.-Nr. ${p.articleNo}` : GRUPPEN_NAME[p.group] ?? p.group,
      titel: p.name,
      zeilen: [p.description],
    },
    {
      marke: 'Veredelung',
      titel: techniken.length ? techniken.join(' & ') : 'Ohne Motiv',
      zeilen: p.prints.length
        ? p.prints.map((d) => `${TECHNIK[d.technique] ?? d.technique} ${zonenName(d.zone)}, ${d.widthCm} cm breit`)
        : ['Im Katalog ist für dieses Teil kein Motiv angegeben.'],
    },
    {
      marke: 'Bestellen',
      titel: p.priceCents != null ? preis(p.priceCents) : 'Preis folgt',
      zeilen: [p.sizes?.length ? `Größen ${p.sizes.join(', ')}` : 'Größen folgen mit der Preisliste.'],
    },
  ]
}

/** Raumfarbe zur Farbe des Teils: bunte Teile färben den Raum in ihrem Ton, neutrale in Vereins-Navy bzw. kühlem Grau. */
export function raumFarbe(hex: string): string {
  const n = parseInt(hex.slice(1), 16)
  const r = ((n >> 16) & 255) / 255
  const g = ((n >> 8) & 255) / 255
  const b = (n & 255) / 255
  const max = Math.max(r, g, b)
  const min = Math.min(r, g, b)
  const l = (max + min) / 2
  const d = max - min
  const s = d === 0 ? 0 : d / (1 - Math.abs(2 * l - 1))
  if (s < 0.12) return l > 0.55 ? '#4a5372' : l > 0.3 ? '#353a58' : '#262b5c'
  const roh = max === r ? ((g - b) / d) % 6 : max === g ? (b - r) / d + 2 : (r - g) / d + 4
  const h = Math.round(roh * 60 + 360) % 360
  return `hsl(${h} ${Math.round(Math.max(s, 0.5) * 100)}% 30%)`
}
