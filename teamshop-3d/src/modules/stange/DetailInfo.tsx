import { useEffect, useRef, useState } from 'react'
import gsap from 'gsap'
import { variantsOf, type CatalogProduct } from '../../data/catalog'
import { formatPrice } from '../../lib/format'
import { useOrderList } from '../../store/orderList'
import { motion, prefersReducedMotion } from '../../motion/tokens'
import { useStange } from './state'
import { railApi } from './RailScene'
import { GRUPPEN_NAME } from './kategorien'
import { variantenName } from './VariantLabels'

/** Info rechts neben dem Teil (Desktop) bzw. als Karte unten (Handy). Blendet ab 65 % des Flugs gestaffelt ein. */
export function DetailInfo({ product }: { product: CatalogProduct }) {
  const ref = useRef<HTMLDivElement>(null)
  const sichtbar = useStange((s) => s.infoSichtbar)
  const ruecken = useStange((s) => s.ruecken)
  const add = useOrderList((s) => s.add)
  // Größe gilt nur für das Teil, für das sie gewählt wurde
  const [wahl, setWahl] = useState<{ id: string; g: string } | null>(null)
  const groesse = wahl?.id === product.id ? wahl.g : null
  const setGroesse = (g: string) => setWahl({ id: product.id, g })
  const [meldung, setMeldung] = useState<string | null>(null)

  useEffect(() => {
    const el = ref.current
    if (!el) return
    const kids = Array.from(el.children)
    const reduced = prefersReducedMotion()
    gsap.killTweensOf([el, ...kids])
    // Die Karte selbst blendet mit: sonst steht auf dem Handy während Flug und Wechsel eine leere Fläche
    if (sichtbar) gsap.to(el, { opacity: 1, duration: reduced ? 0.2 : 0.3, ease: 'power2.out' })
    else gsap.to(el, { opacity: 0, duration: 0.15, ease: 'power2.in' })
    if (sichtbar)
      gsap.to(kids, {
        opacity: 1,
        y: 0,
        duration: reduced ? 0.2 : motion.infoIn.duration,
        ease: motion.infoIn.ease,
        stagger: reduced ? 0 : motion.infoIn.stagger,
      })
    else gsap.to(kids, { opacity: 0, y: reduced ? 0 : 12, duration: 0.15, ease: 'power2.in' })
  }, [sichtbar, product.id])

  useEffect(() => {
    if (!meldung) return
    const t = window.setTimeout(() => setMeldung(null), 2200)
    return () => window.clearTimeout(t)
  }, [meldung])

  const varianten = variantsOf(product)
  const sizes = product.sizes
  const brauchtGroesse = sizes !== null && sizes.length > 0
  const hinzufuegen = () => {
    if (brauchtGroesse && !groesse) {
      setMeldung('Bitte zuerst eine Größe wählen')
      return
    }
    add({ productId: product.id, name: product.name, articleNo: product.articleNo, size: groesse, priceCents: product.priceCents })
    setMeldung('Auf der Bestellliste')
  }

  return (
    <>
      <section ref={ref} className="detail-info" style={{ opacity: 0 }} aria-label={`${product.name}, Details`} aria-live="polite">
        <span className="gruppe">{GRUPPEN_NAME[product.group]}</span>
        <h1>{product.name}</h1>
        {/* Zeile immer zeigen, damit die Karte beim Variantenwechsel nicht springt */}
        <span className="nummer tabular">{product.articleNo ? `Art.-Nr. ${product.articleNo}` : 'Art.-Nr. folgt'}</span>
        <div className="preis tabular">
          {product.priceCents != null ? formatPrice(product.priceCents) : 'Preis folgt'}
          {product.priceCents == null && <small>Der Verein trägt den Preis noch nach.</small>}
        </div>
        <p className="text">{product.description}</p>
        <div className="umschalter" role="group" aria-label="Ansicht">
          <button type="button" aria-pressed={!ruecken} onClick={() => railApi.spinTo(false)}>
            Front
          </button>
          <button type="button" aria-pressed={ruecken} onClick={() => railApi.spinTo(true)}>
            Back
          </button>
        </div>
        {varianten.length > 1 && (
          <div className="varianten" role="group" aria-label="Varianten">
            {varianten.map((v, i) => (
              <button
                key={v.id}
                type="button"
                aria-pressed={v.id === product.id}
                aria-label={`Variante ${i + 1}: ${v.description}`}
                onClick={() => v.id !== product.id && railApi.wipeTo(v.id)}
              >
                <i style={{ background: v.colorHex }} aria-hidden="true" />
                {variantenName(v, varianten)}
              </button>
            ))}
          </div>
        )}
        {brauchtGroesse ? (
          <div className="groessen" role="group" aria-label="Größe">
            {sizes.map((g) => (
              <button key={g} type="button" aria-pressed={groesse === g} onClick={() => setGroesse(g)}>
                {g}
              </button>
            ))}
          </div>
        ) : (
          <p className="leer">Größen trägt der Verein noch nach.</p>
        )}
        <div className="aktion">
          <button type="button" className="knopf" onClick={hinzufuegen}>
            Auf die Bestellliste
          </button>
        </div>
      </section>
      {meldung && (
        <div className="meldung" role="status">
          {meldung}
        </div>
      )}
    </>
  )
}
