import { create } from 'zustand'

/**
 * Zustand von Kleiderstange (A) und Detail (B).
 * Fortlaufende Werte (Versatz, Drehung, Flugfortschritt) liegen NICHT hier, sondern in Refs der Szene,
 * damit React nicht in jedem Bild neu rendert.
 */
export type Phase = 'stange' | 'oeffnen' | 'detail' | 'wechsel' | 'schliessen'

interface StangeState {
  /** Teil unter Maus/Fokus (Index in der Stange) */
  aktiv: number | null
  /** Teil in der Mitte (für Touch und Fortschritt) */
  mitte: number
  phase: Phase
  /** id des Teils in der Detailansicht */
  detailId: string | null
  /** Rücken zeigen (Front/Back-Umschalter) */
  ruecken: boolean
  zoom: boolean
  /** Infotexte sichtbar (ab 65 % des Flugs) */
  infoSichtbar: boolean
  /** Ziel des laufenden Farbwechsels */
  wipeZiel: string | null
  /** Passt die Reihe nicht ganz ins Bild, lässt sich die Stange ziehen */
  ziehbar: boolean
  setAktiv: (i: number | null) => void
  setMitte: (i: number) => void
  set: (s: Partial<Omit<StangeState, 'set' | 'setAktiv' | 'setMitte'>>) => void
}

export const useStange = create<StangeState>((set) => ({
  aktiv: null,
  mitte: 0,
  phase: 'stange',
  detailId: null,
  ruecken: false,
  zoom: false,
  infoSichtbar: false,
  wipeZiel: null,
  ziehbar: true,
  setAktiv: (aktiv) => set({ aktiv }),
  setMitte: (mitte) => set({ mitte }),
  set: (s) => set(s),
}))
