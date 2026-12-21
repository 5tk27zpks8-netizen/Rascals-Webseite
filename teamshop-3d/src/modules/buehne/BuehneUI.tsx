import { useEffect, useMemo, useRef } from 'react'
import gsap from 'gsap'
import { ScrollTrigger } from 'gsap/ScrollTrigger'
import type { CatalogProduct } from '../../data/catalog'
import { variantsOf } from '../../data/catalog'
import { routeToPath, useRouter } from '../../lib/router'
import { motion, prefersReducedMotion, token } from '../../motion/tokens'
import { buehne, useBuehne } from './state'
import { buehneApi } from './api'
import { kapitelInhalt, kapitelVon, namensZeilen, raumFarbe } from './inhalt'

gsap.registerPlugin(ScrollTrigger)

const smooth = (a: number, b: number, x: number) => {
  const t = Math.min(1, Math.max(0, (x - a) / (b - a)))
  return t * t * (3 - 2 * t)
}

/** Farbiger Raum hinter der Bühne: Grundton aus dem mittleren Teil, beim Scrollen flutet die Vereinsfarbe Rot. */
export function BuehneRaum({ items }: { items: CatalogProduct[] }) {
  const ref = useRef<HTMLDivElement>(null)
  useEffect(() => {
    const el = ref.current
    if (!el) return
    const farbe = (i: number) => raumFarbe(items[i]?.colorHex ?? '#21254b')
    el.style.setProperty('--raum-farbe', farbe(useBuehne.getState().index))
    buehneApi.init(items.length, (i) => {
      const t = token('stageSwap')
      gsap.to(el, { '--raum-farbe': farbe(i), duration: t.duration, ease: t.ease, overwrite: 'auto' })
    })
    const tick = () => {
      const p = buehne.p
      el.style.setProperty('--flut', String(smooth(0.06, 0.22, p) * (1 - smooth(0.88, 0.97, p))))
      el.style.setProperty('--licht', String(buehne.licht))
    }
    gsap.ticker.add(tick)
    return () => gsap.ticker.remove(tick)
  }, [items])
  return (
    <div className="buehne-raum" ref={ref} aria-hidden="true">
      <div className="buehne-flut" />
    </div>
  )
}

/** Scrollstrecke der Story: der Fortschritt (scrub 1) treibt Szene und Text. */
export function BuehneScroll() {
  const ref = useRef<HTMLDivElement>(null)
  useEffect(() => {
    const el = ref.current
    if (!el) return
    document.body.classList.add('scrollbar', 'buehne-seite')
    window.scrollTo(0, 0)
    buehne.p = 0
    const tw = gsap.to(buehne, {
      p: 1,
      ease: 'none',
      scrollTrigger: { trigger: el, start: 'top top', end: 'bottom bottom', scrub: prefersReducedMotion() ? true : 1 },
    })
    return () => {
      tw.scrollTrigger?.kill()
      tw.kill()
      buehne.p = 0
      document.body.classList.remove('scrollbar', 'buehne-seite')
      window.scrollTo(0, 0)
    }
  }, [])
  return <div className="buehne-scroll" ref={ref} aria-hidden="true" />
}

/** Oberfläche der Bühne: Name in zwei Zeilen, Linie mit Punkt, Pfeile; beim Scrollen Fortschrittslinie und Kapiteltext. */
export function BuehneUI({ items }: { items: CatalogProduct[] }) {
  const navigate = useRouter((s) => s.navigate)
  const index = useBuehne((s) => s.index)
  const kapitel = useBuehne((s) => s.kapitel)
  const linie = useRef<HTMLDivElement>(null)
  const produkt = items[index]!
  const zeilen = useMemo(() => namensZeilen(produkt, variantsOf(produkt)), [produkt])
  const inhalt = useMemo(() => kapitelInhalt(produkt), [produkt])
  const n = items.length
  const nameT = token('stageName')
  const swapT = token('stageSwap')

  // Kapitel und Fortschrittslinie folgen dem geglätteten Scrollwert
  useEffect(() => {
    const tick = () => {
      const k = kapitelVon(buehne.p)
      if (k !== useBuehne.getState().kapitel) useBuehne.getState().setKapitel(k)
      if (linie.current) linie.current.style.transform = `scaleX(${buehne.p})`
    }
    gsap.ticker.add(tick)
    return () => gsap.ticker.remove(tick)
  }, [])

  // Tastatur: Pfeile wechseln das Teil, solange die Bühne zu sehen ist
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.defaultPrevented || e.altKey || e.ctrlKey || e.metaKey || buehne.p > 0.03) return
      if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') {
        e.preventDefault()
        buehneApi.gehe(e.key === 'ArrowRight' ? 1 : -1)
      }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [])

  // QA: Teil direkt zeigen
  useEffect(() => {
    window.__buehneZeige = (id: string) => {
      const i = items.findIndex((p) => p.id === id)
      if (i >= 0) buehneApi.zeige(i)
    }
    return () => {
      delete window.__buehneZeige
    }
  }, [items])

  const aufBuehne = kapitel === 0
  const text = kapitel >= 1 && kapitel <= 3 ? inhalt[kapitel - 1]! : null
  const zeileStil = (i: number) => ({ animationDuration: `${nameT.duration}s`, animationDelay: `${prefersReducedMotion() ? 0 : i * motion.stageName.stagger}s` })
  const detailHref = routeToPath({ name: 'produkt', id: produkt.id })
  const geheDetail = (e: React.MouseEvent) => {
    if (e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey) return
    e.preventDefault()
    navigate({ name: 'produkt', id: produkt.id })
  }

  return (
    <>
      <div className="buehne-fortschritt" aria-hidden="true">
        <div ref={linie} />
      </div>

      <section className="buehne-name" data-weg={!aufBuehne} aria-live="polite" aria-label="Teil auf der Bühne">
        <h1 key={produkt.id}>
          {zeilen.map((z, i) => (
            <span className="maske" key={i}>
              <span className="zeile" style={zeileStil(i)}>
                {z}
              </span>
            </span>
          ))}
        </h1>
        <div className="buehne-punktlinie" aria-hidden="true">
          <span style={{ left: `${n > 1 ? (index / (n - 1)) * 100 : 50}%`, transitionDuration: `${swapT.duration}s` }} />
        </div>
        <p className="buehne-zaehler tabular">
          {index + 1} / {n}
        </p>
      </section>

      <div className="buehne-pfeile" data-weg={!aufBuehne}>
        <button type="button" aria-label="Vorheriges Teil" onClick={() => buehneApi.gehe(-1)}>
          <svg viewBox="0 0 24 24" aria-hidden="true">
            <path d="M15 5l-7 7 7 7" />
          </svg>
        </button>
        <button type="button" aria-label="Nächstes Teil" onClick={() => buehneApi.gehe(1)}>
          <svg viewBox="0 0 24 24" aria-hidden="true">
            <path d="M9 5l7 7-7 7" />
          </svg>
        </button>
      </div>

      <p className="buehne-hinweis" data-weg={!aufBuehne}>
        Scrollen für die Geschichte
      </p>

      {text && (
        <article className="buehne-text" key={`${produkt.id}-${kapitel}`} aria-live="polite">
          <span className="maske">
            <span className="zeile buehne-marke" style={zeileStil(0)}>
              {text.marke}
            </span>
          </span>
          <h2>
            <span className="maske">
              <span className="zeile" style={zeileStil(1)}>
                {text.titel}
              </span>
            </span>
          </h2>
          {text.zeilen.map((z, i) => (
            <span className="maske" key={i}>
              <span className="zeile buehne-absatz" style={zeileStil(i + 2)}>
                {z}
              </span>
            </span>
          ))}
          {kapitel === 3 && (
            <span className="maske">
              <a className="zeile buehne-knopf" style={zeileStil(text.zeilen.length + 2)} href={detailHref} onClick={geheDetail}>
                Im Detail ansehen
              </a>
            </span>
          )}
        </article>
      )}

      {kapitel === 5 && (
        <div className="buehne-ende">
          <a
            className="buehne-knopf"
            href={routeToPath({ name: 'stange', group: null })}
            onClick={(e) => {
              if (e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey) return
              e.preventDefault()
              navigate({ name: 'stange', group: null })
            }}
          >
            Zur Kleiderstange
          </a>
          <button type="button" className="buehne-nach-oben" onClick={() => window.scrollTo({ top: 0, behavior: prefersReducedMotion() ? 'auto' : 'smooth' })}>
            Zurück zur Bühne
          </button>
        </div>
      )}
    </>
  )
}
