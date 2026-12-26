/**
 * Alle Bewegungswerte des Shops (Briefing §6). Dauer in Sekunden, Easing als GSAP-Name.
 * Reihenfolge und Überlappung stammen aus docs/MOTION-SPEC.md.
 */
export const motion = {
  hoverTurn: { duration: 0.45, ease: 'power3.out' },
  neighbourShift: { duration: 0.5, ease: 'power3.out' },
  flight: { duration: 0.75, ease: 'expo.inOut' },
  dimOthers: { duration: 0.4, ease: 'power2.out' },
  infoIn: { duration: 0.35, ease: 'power2.out', startAt: 0.65, stagger: 0.05 },
  variant: { duration: 0.8, ease: 'power2.inOut' },
  carousel: { duration: 0.7, ease: 'power3.inOut' },
  blurSwap: { duration: 0.4, ease: 'power2.out' },
  gate: { duration: 1.2, ease: 'power2.inOut' },
  enterStore: { duration: 1.6, ease: 'expo.inOut' },
  // Modul E, gemessen in Video 00-14-18 (docs/MOTION-SPEC.md)
  stageIn: { duration: 0.6, ease: 'power2.out' },
  stageSwap: { duration: 0.7, ease: 'power3.inOut' },
  stageName: { duration: 0.35, ease: 'power3.out', stagger: 0.06 },
} as const

/** Zusatzwerte, die aus den Referenzvideos gemessen wurden. */
export const physics = {
  /** Pendelausschlag beim Ziehen der Stange, Grad */
  maxSwingDeg: 4,
  /** Trägheit: Abklingen je Sekunde (0..1) */
  dragFriction: 0.9,
  /** Ziehen: Pixel je Teilbreite für das Einrasten */
  snap: true,
  /** Detail: Platzhöhe des Teils als Anteil der Bildhöhe */
  detailHeight: 0.7,
  /** andere Teile beim Detail: Unschärfe in px und Deckkraft */
  dimBlurPx: 20,
  dimOpacity: 0.2,
  /** Hover-Welle: Verzögerung je Nachbar, s */
  waveStagger: 0.035,
} as const

export type MotionToken = keyof typeof motion

/** Bei prefers-reduced-motion werden Bewegungen zu kurzen Überblendungen. */
export const reducedCrossfade = { duration: 0.2, ease: 'none' } as const

export function prefersReducedMotion(): boolean {
  return typeof window !== 'undefined' && window.matchMedia?.('(prefers-reduced-motion: reduce)').matches === true
}

export function token(name: MotionToken): { duration: number; ease: string } {
  return prefersReducedMotion() ? reducedCrossfade : motion[name]
}
