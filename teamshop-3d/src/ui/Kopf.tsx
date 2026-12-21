import { useOrderList } from '../store/orderList'
import { routeToPath, useRouter, type Route } from '../lib/router'

const SEITEN: { label: string; route: Route; aktiv: Route['name'][] }[] = [
  { label: 'Kleiderstange', route: { name: 'stange', group: null }, aktiv: ['stange', 'produkt'] },
  { label: 'Bühne', route: { name: 'story' }, aktiv: ['story'] },
]

/** Kopfzeile: Marke links, Navigation mittig, Bestellliste rechts. */
export function Kopf() {
  const route = useRouter((s) => s.route)
  const navigate = useRouter((s) => s.navigate)
  const anzahl = useOrderList((s) => s.items.reduce((n, i) => n + i.qty, 0))
  const go = (e: React.MouseEvent, r: Route) => {
    if (e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey) return
    e.preventDefault()
    navigate(r)
  }
  return (
    <header className="kopf">
      <a className="marke" href={routeToPath({ name: 'stange', group: null })} onClick={(e) => go(e, { name: 'stange', group: null })}>
        <span className="marke-zeichen" aria-hidden="true">
          R
        </span>
        <span>
          RASCALS
          <small>TEAMSHOP</small>
        </span>
      </a>
      <nav className="nav" aria-label="Bereiche">
        {SEITEN.map((s) => (
          <a key={s.label} href={routeToPath(s.route)} aria-current={s.aktiv.includes(route.name) ? 'page' : undefined} onClick={(e) => go(e, s.route)}>
            {s.label}
          </a>
        ))}
      </nav>
      <a className="liste-knopf" href={routeToPath({ name: 'bestellliste' })} onClick={(e) => go(e, { name: 'bestellliste' })} aria-current={route.name === 'bestellliste' ? 'page' : undefined}>
        Bestellliste
        <span className="zahl tabular" aria-label={`${anzahl} Teile`}>
          {anzahl}
        </span>
      </a>
    </header>
  )
}
