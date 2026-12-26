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
import { StageScene } from './modules/buehne/StageScene'
import { BuehneRaum, BuehneScroll, BuehneUI } from './modules/buehne/BuehneUI'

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
  const story = route.name === 'story'
  const sichtbar = stange || story
  // Bühne (Modul E): Hoodies & Sweater, die als 3D-Modell vorliegen
  const buehnenTeile = useMemo(() => teileDerKategorie('hoodie'), [])

  // neue Stange: Hover und Mitte zurücksetzen
  useEffect(() => useStange.setState({ aktiv: null, mitte: 0 }), [kategorie])

  // Unbekanntes Produkt oder eines ohne 3D-Modell: zurück zur passenden Stange
  useEffect(() => {
    if (route.name === 'produkt' && !items.some((p) => p.id === route.id)) navigate({ name: 'stange', group: kategorie }, { replace: true })
  }, [route, items, kategorie, navigate])

  useEffect(() => {
    const p = route.name === 'produkt' ? byId.get(route.id) : null
    document.title = p ? `${p.name} · Rascals Teamshop` : route.name === 'bestellliste' ? 'Bestellliste · Rascals Teamshop' : route.name === 'story' ? 'Bühne · Rascals Teamshop' : 'Rascals Teamshop'
  }, [route])

  return (
    <>
      <div className="stage" aria-hidden={!sichtbar} data-dark={story} data-scroll={story} style={{ visibility: sichtbar ? 'visible' : 'hidden' }}>
        {stange && <Laufband kategorie={kategorie} />}
        {story && <BuehneRaum items={buehnenTeile} />}
        <Canvas
          shadows="percentage"
          dpr={[1, 2]}
          frameloop={sichtbar ? 'always' : 'never'}
          camera={{ fov: CAMERA.fov, position: [0, CAMERA.y, CAMERA.z], near: 0.05, far: 30 }}
          gl={{ antialias: true, toneMapping: THREE.NeutralToneMapping, toneMappingExposure: 1.12, powerPreference: 'high-performance' }}
        >
          {!story && (
            <>
              <Studio />
              <DimCompositor dim={dim} />
              <Suspense fallback={null}>
                <RailScene key={kategorie} items={items} dim={dim} />
              </Suspense>
            </>
          )}
          {story && (
            <Suspense fallback={null}>
              <StageScene items={buehnenTeile} />
            </Suspense>
          )}
        </Canvas>
      </div>
      <div className="ui">
        <Kopf />
        {stange && <StangeUI items={items} kategorie={kategorie} />}
        {story && <BuehneUI items={buehnenTeile} />}
      </div>
      {story && <BuehneScroll />}
      {route.name === 'bestellliste' && <Bestellliste />}
    </>
  )
}
