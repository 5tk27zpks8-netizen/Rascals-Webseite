import gsap from 'gsap'
import { token } from '../../motion/tokens'
import { buehne, useBuehne, wrap } from './state'

let anzahl = 0
let ziel = 0
let raumFuer: (index: number) => void = () => {}

/** Steuerung der Reihe von außen (Pfeile, Tastatur, Klick auf ein Nachbarteil, QA). */
export const buehneApi = {
  init(n: number, onRaum: (index: number) => void) {
    anzahl = n
    raumFuer = onRaum
    gsap.killTweensOf(buehne, 'pos')
    ziel = buehne.pos = Math.round(buehne.pos)
  },
  /** stageSwap: Reihe rückt um `delta` Positionen; Licht, Raumfarbe, Name und Punkt folgen */
  gehe(delta: number) {
    if (!anzahl || delta === 0) return
    ziel = Math.round(ziel) + delta
    const t = token('stageSwap')
    const i = wrap(ziel, anzahl)
    useBuehne.getState().setIndex(i)
    raumFuer(i)
    gsap.to(buehne, { pos: ziel, duration: t.duration * Math.min(2, Math.max(1, Math.abs(delta) * 0.75)), ease: t.ease, overwrite: 'auto' })
  },
  /** direkt zu einem Teil */
  zeige(i: number) {
    if (!anzahl) return
    const cur = wrap(Math.round(ziel), anzahl)
    let d = i - cur
    if (d > anzahl / 2) d -= anzahl
    if (d < -anzahl / 2) d += anzahl
    this.gehe(d)
  },
}
