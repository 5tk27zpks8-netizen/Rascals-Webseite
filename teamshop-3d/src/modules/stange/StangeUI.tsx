import { useEffect } from 'react'
import type { CatalogProduct } from '../../data/catalog'
import { byId } from '../../data/catalog'
import { goBack, useRouter } from '../../lib/router'
import { useStange } from './state'
import { railApi } from './RailScene'
import { KATEGORIEN, type KategorieId, GRUPPEN_NAME } from './kategorien'
import { DetailInfo } from './DetailInfo'
import { nachbar } from './nachbar'

interface Props {
  items: CatalogProduct[]
  kategorie: KategorieId
}

/** Oberfläche über der Kleiderstange (Modul A) und der Detailansicht (Modul B). */
export function StangeUI({ items, kategorie }: Props) {
  const route = useRouter((s) => s.route)
  const navigate = useRouter((s) => s.navigate)
  const phase = useStange((s) => s.phase)
  const aktiv = useStange((s) => s.aktiv)
  const mitte = useStange((s) => s.mitte)
  const ziehbar = useStange((s) => s.ziehbar)
  const zoom = useStange((s) => s.zoom)
  const detailId = useStange((s) => s.detailId)
  const detail = detailId ? byId.get(detailId) ?? null : null
  const imDetail = phase !== 'stange'
  // Beim Rückflug verschwinden die Detail-Bedienelemente sofort, Kategorien und Laufband werden mit der Stange wieder scharf
  const infoSichtbar = useStange((s) => s.infoSichtbar)
  // Beim Öffnen erscheinen X, Pfeile und Zoom zusammen mit der Info (ab 65 % des Flugs), beim Rückflug sind sie sofort weg
  const weg = phase === 'schliessen' || (phase === 'oeffnen' && !infoSichtbar)
  const dimmen = imDetail && phase !== 'schliessen'
  const wegStil = { opacity: weg ? 0 : 1, transition: weg ? 'opacity 150ms ease-in' : 'opacity 350ms ease-out 300ms', pointerEvents: weg ? ('none' as const) : undefined }
  const zeige = aktiv ?? null
  const name = zeige !== null ? items[zeige] : null
  const kat = KATEGORIEN.find((k) => k.id === kategorie)!

  // Tastatur: Pfeile wandern/blättern, Enter öffnet, Esc schließt
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.defaultPrevented || e.altKey || e.ctrlKey || e.metaKey) return
      const t = e.target as HTMLElement | null
      if (t && (t.tagName === 'INPUT' || t.tagName === 'SELECT' || t.tagName === 'TEXTAREA')) return
      const st = useStange.getState()
      if (st.phase !== 'stange' && st.detailId) {
        if (e.key === 'Escape') {
          e.preventDefault()
          if (st.zoom) railApi.zoom(false)
          else goBack({ name: 'stange', group: kategorie })
        } else if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') {
          e.preventDefault()
          const to = nachbar(items, st.detailId, e.key === 'ArrowRight' ? 1 : -1)
          if (to) navigate({ name: 'produkt', id: to }, { replace: true })
        }
        return
      }
      if (st.phase !== 'stange' || items.length === 0) return
      if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') {
        e.preventDefault()
        const from = st.aktiv ?? st.mitte
        const i = Math.max(0, Math.min(items.length - 1, from + (e.key === 'ArrowRight' ? 1 : -1)))
        railApi.centerOn(i)
        st.setAktiv(i)
      } else if (e.key === 'Enter' && st.aktiv !== null && t?.tagName !== 'BUTTON') {
        e.preventDefault()
        navigate({ name: 'produkt', id: items[st.aktiv]!.id })
      }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [items, kategorie, navigate])

  const fortschritt = items.length > 1 ? mitte / (items.length - 1) : 1
  const vor = detailId ? nachbar(items, detailId, -1) : null
  const nach = detailId ? nachbar(items, detailId, 1) : null

  return (
    <>
      <nav className="kategorien nicht-drucken" aria-label="Kategorien" data-dim={dimmen}>
        {KATEGORIEN.map((k) => (
          <button
            key={k.id}
            type="button"
            aria-pressed={k.id === kategorie}
            disabled={imDetail}
            onClick={() => navigate({ name: 'stange', group: k.id }, { replace: route.name === 'stange' })}
          >
            {k.label}
          </button>
        ))}
      </nav>

      {!imDetail && (
        <>
          <div className="stange-name" data-sichtbar={name !== null} aria-hidden={name === null}>
            <strong>{name?.name ?? '\u00a0'}</strong>
            <span>{name ? GRUPPEN_NAME[name.group] : '\u00a0'}</span>
          </div>
          <p className="hinweis">{ziehbar ? 'Ziehen zum Blättern · Klick öffnet' : 'Klick öffnet'}</p>
          {ziehbar && (
            <div className="fortschritt" role="progressbar" aria-label="Position an der Stange" aria-valuemin={1} aria-valuemax={items.length} aria-valuenow={mitte + 1}>
              <i style={{ width: `${Math.max(8, fortschritt * 100)}%` }} />
            </div>
          )}
          <ul className="teile-liste" aria-label={`${kat.label}: Teile an der Stange`}>
            {items.map((p, i) => (
              <li key={p.id}>
                <button
                  type="button"
                  onFocus={() => {
                    railApi.centerOn(i)
                    useStange.getState().setAktiv(i)
                  }}
                  onClick={() => navigate({ name: 'produkt', id: p.id })}
                >
                  {p.name} ansehen
                </button>
              </li>
            ))}
          </ul>
        </>
      )}

      {imDetail && detail && (
        <>
          <DetailInfo product={detail} />
          <button type="button" className="schliessen" style={wegStil} aria-label="Schließen" onClick={() => goBack({ name: 'stange', group: kategorie })}>
            ✕
          </button>
          <div className="blaettern" style={wegStil}>
            <button type="button" aria-label="Vorheriges Teil" disabled={!vor} onClick={() => vor && navigate({ name: 'produkt', id: vor }, { replace: true })}>
              ←
            </button>
            <span className="tabular">
              {items.findIndex((p) => p.id === detail.id) + 1} / {items.length}
            </span>
            <button type="button" aria-label="Nächstes Teil" disabled={!nach} onClick={() => nach && navigate({ name: 'produkt', id: nach }, { replace: true })}>
              →
            </button>
          </div>
          <button type="button" className="knopf leise zoom-knopf" style={wegStil} aria-pressed={zoom} onClick={() => railApi.zoom(!zoom)}>
            {zoom ? 'Zoom aus' : 'Zoom'}
          </button>
        </>
      )}
    </>
  )
}

/** Rotes Laufband unter der Stange. Liegt in der Bühne hinter dem Canvas, damit die Teile davor hängen. */
export function Laufband({ kategorie }: { kategorie: KategorieId }) {
  const dimmen = useStange((s) => s.phase === 'oeffnen' || s.phase === 'detail' || s.phase === 'wechsel')
  const kat = KATEGORIEN.find((k) => k.id === kategorie)!
  return (
    <div className="laufband" data-dim={dimmen} aria-hidden="true">
      {[0, 1].map((n) => (
        <div className="laufband-spur" key={n}>
          {Array.from({ length: 6 }, (_, i) => (
            <span key={i}>{i % 2 ? kat.label.toUpperCase() : 'HELLENSTEIN RASCALS TEAMSHOP'}</span>
          ))}
        </div>
      ))}
    </div>
  )
}
