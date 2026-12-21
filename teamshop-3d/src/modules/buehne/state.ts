import { create } from 'zustand'

/** Laufende Werte der Bühne, die jedes Bild gelesen werden (kein React-Zustand). */
export const buehne = {
  /** Position der Reihe (Index, stetig während des Wechsels) */
  pos: 0,
  /** Scroll-Fortschritt der Story 0..1 (geglättet durch scrub) */
  p: 0,
  /** Helligkeit des Lichtkegels auf dem mittleren Teil 0..1 */
  licht: 0,
}

interface BuehneState {
  index: number
  kapitel: number
  setIndex: (i: number) => void
  setKapitel: (k: number) => void
}

export const useBuehne = create<BuehneState>((set) => ({
  index: 0,
  kapitel: 0,
  setIndex: (index) => set({ index }),
  setKapitel: (kapitel) => set({ kapitel }),
}))

/** Index im Ring der Teile */
export function wrap(i: number, n: number): number {
  return ((i % n) + n) % n
}

/** Abstand eines Teils zur Mitte im Ring, im Bereich (−n/2, n/2] */
export function slotVon(i: number, pos: number, n: number): number {
  let s = (i - pos) % n
  if (s > n / 2) s -= n
  if (s <= -n / 2) s += n
  return s
}
