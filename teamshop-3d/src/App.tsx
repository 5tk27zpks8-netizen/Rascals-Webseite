import { Suspense, useEffect, useMemo } from 'react'
import { Canvas } from '@react-three/fiber'
import * as THREE from 'three'
import { byId } from './data/catalog'
import { useRouter } from './lib/router'
import { Studio } from './three/Studio'
import { DimCompositor } from './three/DimCompositor'
import { RailScene } from './modules/stange/RailScene'
import { Laufband, StangeUI } from './modules/stange/StangeUI'
import { CAMERA } from './modules/stange/layout'
import { istKategorie, kategorieVon, teileDerKategorie, type KategorieId } from './modules/stange/kategorien'
import { Bestellliste } from './modules/bestellliste/Bestellliste'
import { Kopf } from './ui/Kopf'
import { useStange } from './modules/stange/state'

const STANDARD: KategorieId = 'hoodie'

/** Welche Stange gerade hängt: aus der Adresse (?kategorie=…) oder aus dem geöffneten Produkt. */
function useKategorie(): KategorieId {
  const route = useRouter((s) => s.route)
  if (route.name === 'produkt') {
    const p = byId.get(route.id)
    return p ? kategorieVon(p) : STANDARD
  }
  if (route.name === 'stange' && istKategorie(route.group)) return route.group
  return STANDARD
}

export function App() {
  const route = useRouter((s) => s.route)
  const navigate = useRouter((s) => s.navigate)
  const kategorie = useKategorie()
  const items = useMemo(() => teileDerKategorie(kategorie), [kategorie])
  const dim = useMemo(() => ({ current: 0 }), [])
  const stange = route.name === 'stange' || route.name === 'produkt'

  // neue Stange: Hover und Mitte zurücksetzen
  useEffect(() => useStange.setState({ aktiv: null, mitte: 0 }), [kategorie])

  // Unbekanntes Produkt oder eines ohne 3D-Modell: zurück zur passenden Stange
  useEffect(() => {
    if (route.name === 'produkt' && !items.some((p) => p.id === route.id)) navigate({ name: 'stange', group: kategorie }, { replace: true })
  }, [route, items, kategorie, navigate])

  useEffect(() => {
    const p = route.name === 'produkt' ? byId.get(route.id) : null
    document.title = p ? `${p.name} · Rascals Teamshop` : route.name === 'bestellliste' ? 'Bestellliste · Rascals Teamshop' : 'Rascals Teamshop'
  }, [route])

  return (
    <>
      <div className="stage" aria-hidden={!stange} style={{ visibility: stange ? 'visible' : 'hidden' }}>
        {stange && <Laufband kategorie={kategorie} />}
        <Canvas
          shadows="percentage"
          dpr={[1, 2]}
          frameloop={stange ? 'always' : 'never'}
          camera={{ fov: CAMERA.fov, position: [0, CAMERA.y, CAMERA.z], near: 0.05, far: 30 }}
          gl={{ antialias: true, toneMapping: THREE.NeutralToneMapping, toneMappingExposure: 0.92, powerPreference: 'high-performance' }}
        >
          <Studio />
          <DimCompositor dim={dim} />
          <Suspense fallback={null}>
            <RailScene key={kategorie} items={items} dim={dim} />
          </Suspense>
        </Canvas>
      </div>
      <div className="ui">
        <Kopf />
        {stange && <StangeUI items={items} kategorie={kategorie} />}
      </div>
      {route.name === 'bestellliste' && <Bestellliste />}
    </>
  )
}
