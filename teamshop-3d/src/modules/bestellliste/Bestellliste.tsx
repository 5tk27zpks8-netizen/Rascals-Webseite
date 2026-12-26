import { useEffect, useRef } from 'react'
import { useOrderList, toCsv, totalCents } from '../../store/orderList'
import { formatPrice } from '../../lib/format'
import { useRouter } from '../../lib/router'

/** Bestellliste: bleibt im Browser gespeichert, Export als CSV und Druckansicht. Kein Bezahlvorgang. */
export function Bestellliste() {
  const items = useOrderList((s) => s.items)
  const setQty = useOrderList((s) => s.setQty)
  const remove = useOrderList((s) => s.remove)
  const clear = useOrderList((s) => s.clear)
  const navigate = useRouter((s) => s.navigate)
  const h1 = useRef<HTMLHeadingElement>(null)
  const summe = totalCents(items)
  const stueck = items.reduce((n, i) => n + i.qty, 0)

  useEffect(() => {
    document.body.classList.add('scrollbar')
    h1.current?.focus()
    return () => document.body.classList.remove('scrollbar')
  }, [])

  const exportCsv = () => {
    const blob = new Blob([toCsv(items)], { type: 'text/csv;charset=utf-8' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `rascals-bestellliste-${new Date().toISOString().slice(0, 10)}.csv`
    document.body.append(a)
    a.click()
    a.remove()
    URL.revokeObjectURL(url)
  }

  return (
    <main className="seite">
      <header className="seite-kopf">
        <h1 ref={h1} tabIndex={-1}>
          Bestellliste
        </h1>
        <p>
          Die Liste bleibt in diesem Browser gespeichert. Exportiere sie als CSV oder drucke sie aus und gib sie beim Verein ab. Bezahlt wird nicht hier.
        </p>
      </header>

      {items.length === 0 ? (
        <div className="liste-leer">
          <p>Noch nichts auf der Liste. Öffne ein Teil an der Stange und setze es mit „Auf die Bestellliste“ hierher.</p>
          <button type="button" className="knopf" onClick={() => navigate({ name: 'stange', group: null })}>
            Zur Kleiderstange
          </button>
        </div>
      ) : (
        <>
          <table className="liste-tabelle">
            <thead>
              <tr>
                <th scope="col">Produkt</th>
                <th scope="col">Art.-Nr.</th>
                <th scope="col">Größe</th>
                <th scope="col">Menge</th>
                <th scope="col" className="zahl">
                  Einzelpreis
                </th>
                <th scope="col" className="nicht-drucken">
                  <span className="sr-only">Entfernen</span>
                </th>
              </tr>
            </thead>
            <tbody>
              {items.map((i) => (
                <tr key={`${i.productId}|${i.size ?? ''}`}>
                  <th scope="row">
                    <button type="button" className="liste-link" onClick={() => navigate({ name: 'produkt', id: i.productId })}>
                      {i.name}
                    </button>
                  </th>
                  <td className="tabular">{i.articleNo ?? '–'}</td>
                  <td>{i.size ?? '–'}</td>
                  <td>
                    <label className="sr-only" htmlFor={`menge-${i.productId}-${i.size ?? ''}`}>
                      Menge {i.name}
                    </label>
                    <input
                      id={`menge-${i.productId}-${i.size ?? ''}`}
                      className="menge tabular"
                      type="number"
                      min={0}
                      max={99}
                      inputMode="numeric"
                      value={i.qty}
                      onChange={(e) => setQty(i.productId, i.size, Math.round(Number(e.target.value) || 0))}
                    />
                  </td>
                  <td className="zahl tabular">{i.priceCents != null ? formatPrice(i.priceCents) : 'folgt'}</td>
                  <td className="nicht-drucken">
                    <button type="button" className="knopf leise klein" onClick={() => remove(i.productId, i.size)} aria-label={`${i.name} entfernen`}>
                      Entfernen
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
            <tfoot>
              <tr>
                <th scope="row" colSpan={3}>
                  Summe
                </th>
                <td className="tabular">{stueck} Stück</td>
                <td className="zahl tabular">{summe != null ? formatPrice(summe) : 'folgt, sobald alle Preise feststehen'}</td>
                <td className="nicht-drucken" />
              </tr>
            </tfoot>
          </table>
          <div className="aktion nicht-drucken">
            <button type="button" className="knopf" onClick={exportCsv}>
              Als CSV exportieren
            </button>
            <button type="button" className="knopf leise" onClick={() => window.print()}>
              Drucken
            </button>
            <button type="button" className="knopf leise" onClick={() => window.confirm('Liste wirklich leeren?') && clear()}>
              Liste leeren
            </button>
          </div>
        </>
      )}
    </main>
  )
}
