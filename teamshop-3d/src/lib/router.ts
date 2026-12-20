import { create } from 'zustand'

/** Seiten des Shops. Jedes Produkt hat eine eigene Adresse: /produkt/<id>. */
export type Route =
  | { name: 'stange'; group: string | null }
  | { name: 'produkt'; id: string }
  | { name: 'looks'; look: string | null }
  | { name: 'zubehoer' }
  | { name: 'story' }
  | { name: 'store' }
  | { name: 'kabine' }
  | { name: 'bestellliste' }

const base = import.meta.env.BASE_URL.replace(/\/$/, '')

export function parseRoute(pathname: string, search = ''): Route {
  const path = pathname.startsWith(base) ? pathname.slice(base.length) : pathname
  const parts = path.split('/').filter(Boolean).map(decodeURIComponent)
  const q = new URLSearchParams(search)
  switch (parts[0]) {
    case 'produkt':
      return parts[1] ? { name: 'produkt', id: parts[1] } : { name: 'stange', group: null }
    case 'looks':
      return { name: 'looks', look: parts[1] ?? null }
    case 'zubehoer':
      return { name: 'zubehoer' }
    case 'story':
      return { name: 'story' }
    case 'store':
      return { name: 'store' }
    case 'kabine':
      return { name: 'kabine' }
    case 'bestellliste':
      return { name: 'bestellliste' }
    default:
      return { name: 'stange', group: q.get('kategorie') }
  }
}

export function routeToPath(r: Route): string {
  switch (r.name) {
    case 'produkt':
      return `${base}/produkt/${encodeURIComponent(r.id)}`
    case 'looks':
      return `${base}/looks${r.look ? `/${encodeURIComponent(r.look)}` : ''}`
    case 'stange':
      return `${base}/${r.group ? `?kategorie=${encodeURIComponent(r.group)}` : ''}`
    default:
      return `${base}/${r.name}`
  }
}

interface RouterState {
  route: Route
  /** Seite, von der aus ein Produkt geöffnet wurde (für den Rückflug) */
  previous: Route | null
  navigate: (r: Route, opts?: { replace?: boolean }) => void
}

export const useRouter = create<RouterState>((set, get) => ({
  route: typeof window === 'undefined' ? { name: 'stange', group: null } : parseRoute(window.location.pathname, window.location.search),
  previous: null,
  navigate: (r, opts) => {
    const path = routeToPath(r)
    if (typeof window !== 'undefined') {
      // tiefe: wie viele Shop-Einträge unter diesem liegen (0 = Einstieg von außen)
      const tiefe = Number(window.history.state?.tiefe ?? 0)
      if (opts?.replace) window.history.replaceState({ path, tiefe }, '', path)
      else window.history.pushState({ path, tiefe: tiefe + 1 }, '', path)
    }
    set({ previous: get().route, route: r })
  },
}))

if (typeof window !== 'undefined') {
  window.addEventListener('popstate', () => {
    useRouter.setState((s) => ({ previous: s.route, route: parseRoute(window.location.pathname, window.location.search) }))
  })
}

/** Zurück: nutzt die Browser-Historie, wenn sie aus dem Shop stammt, sonst direkt zur Stange. */
export function goBack(fallback: Route = { name: 'stange', group: null }) {
  const { previous, navigate } = useRouter.getState()
  // nur zurück, wenn darunter ein Shop-Eintrag liegt; sonst führte history.back() aus dem Shop hinaus
  if (previous && typeof window !== 'undefined' && Number(window.history.state?.tiefe ?? 0) > 0) window.history.back()
  else navigate(fallback, { replace: true })
}
