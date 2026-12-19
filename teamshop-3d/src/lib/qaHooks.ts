import gsap from 'gsap'

/**
 * Messpunkte für die visuelle Abnahme (Playwright): Zeitlupe für Zwischenbilder und Bildschirmlage der Farbetiketten.
 * Ohne Wirkung auf den normalen Betrieb.
 */
declare global {
  interface Window {
    __gsapTimeScale?: number
    __etiketten?: () => { x: number; y: number } | null
  }
}

export function installQaHooks() {
  if (typeof window === 'undefined') return
  // Unter Playwright (Software-Renderer, lange Bilder) soll GSAP der echten Zeit folgen statt zu bremsen
  if (navigator.webdriver) gsap.ticker.lagSmoothing(0)
  Object.defineProperty(window, '__gsapTimeScale', {
    configurable: true,
    get: () => gsap.globalTimeline.timeScale(),
    set: (v: number) => gsap.globalTimeline.timeScale(v),
  })
}
