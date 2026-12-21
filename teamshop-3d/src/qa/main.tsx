import { StrictMode, Suspense, useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { Canvas } from '@react-three/fiber'
import * as THREE from 'three'
import { byId } from '../data/catalog'
import { baseInfo } from '../three/Garment'
import { HangingGarment } from '../three/HangingGarment'
import { Studio } from '../three/Studio'

declare global {
  interface Window {
    __qaReady?: boolean
    __qaAngle?: (deg: number) => void
    __qaTilt?: (deg: number) => void
    __qaKind?: string
  }
}

/** Modellprüfung: ein Produkt, Winkel per ?winkel= oder window.__qaAngle(deg). Für visual-qa. */
function QaView() {
  const q = new URLSearchParams(location.search)
  const product = byId.get(q.get('id') ?? '')
  const [angle, setAngle] = useState(Number(q.get('winkel') ?? 0))
  // Neigung nach vorne (negativ = Unterseite zur Kamera), für die Untersicht von Kopfbedeckungen
  const [tilt, setTilt] = useState(Number(q.get('neigung') ?? 0))
  const lod = q.get('lod') === 'rack' ? 'rack' : 'detail'
  useEffect(() => {
    window.__qaAngle = (d: number) => setAngle(d)
    window.__qaTilt = (d: number) => setTilt(d)
  }, [])
  if (!product) return <p style={{ font: '16px sans-serif', padding: 24 }}>Unbekanntes Produkt.</p>
  const info = baseInfo[product.base]
  window.__qaKind = info?.kind
  if (!info) return <p style={{ font: '16px sans-serif', padding: 24 }}>Für {product.base} gibt es noch kein Modell.</p>
  const min = new THREE.Vector3(...(info.bbox.min as [number, number, number]))
  const max = new THREE.Vector3(...(info.bbox.max as [number, number, number]))
  const top = info.kind === 'top' ? Math.max(max.y, 0.2) : max.y
  // Drehachse durch die Mitte der Grundfläche, damit kleine Teile (Caps) groß genug erscheinen
  const pivot = new THREE.Vector3((min.x + max.x) / 2, 0, (min.z + max.z) / 2)
  const center = new THREE.Vector3(0, (min.y + top) / 2, 0)
  const radius = 1.04 * Math.max(max.x - pivot.x, pivot.x - min.x, max.z - pivot.z, pivot.z - min.z)
  // Bildformat 700×900: sichtbare Breite = Höhe × 0,778; Drehung braucht die volle Breite 2·Radius
  const h = Math.max(top - min.y, (radius * 2) / (700 / 900)) * 1.14
  // Kopfbedeckungen wie im Katalog leicht von oben (Caps 14°, Beanies 8°), Kleidung frontal
  const dist = h / (2 * Math.tan((22 * Math.PI) / 360))
  const elev = info.kind === 'cap' ? (14 * Math.PI) / 180 : info.kind === 'beanie' ? (8 * Math.PI) / 180 : 0
  const camPos: [number, number, number] = [center.x, center.y + Math.sin(elev) * dist, Math.cos(elev) * dist]
  return (
    <Canvas
      shadows
      dpr={[1, 2]}
      gl={{ antialias: true, toneMapping: THREE.NeutralToneMapping, toneMappingExposure: 1.12, preserveDrawingBuffer: true }}
      camera={{ fov: 22, position: camPos, near: 0.05, far: 20 }}
      onCreated={({ camera }) => camera.lookAt(center)}
    >
      <color attach="background" args={['#dcdde1']} />
      <Studio />
      <Suspense fallback={null}>
        <group position={[0, center.y, 0]} rotation-x={(tilt * Math.PI) / 180}>
        <group position={[0, -center.y, 0]} rotation-y={(angle * Math.PI) / 180}>
          <group position={[-pivot.x, 0, -pivot.z]}>
            <HangingGarment product={product} lod={lod} onReady={() => (window.__qaReady = true)} />
          </group>
        </group>
        </group>
      </Suspense>
      <mesh rotation-x={-Math.PI / 2} position-y={min.y - 0.02} receiveShadow visible={tilt === 0 && info.kind === 'top'}>
        <planeGeometry args={[6, 6]} />
        <shadowMaterial opacity={0.12} />
      </mesh>
    </Canvas>
  )
}

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <QaView />
  </StrictMode>,
)
