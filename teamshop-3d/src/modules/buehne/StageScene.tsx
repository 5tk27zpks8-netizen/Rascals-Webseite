import { Suspense, useEffect, useMemo, useRef, useState } from 'react'
import { useFrame, useThree, type ThreeEvent } from '@react-three/fiber'
import { Environment, Lightformer } from '@react-three/drei'
import * as THREE from 'three'
import gsap from 'gsap'
import type { CatalogProduct } from '../../data/catalog'
import { HangingGarment, type HookFit } from '../../three/HangingGarment'
import { createGarmentUniforms, type GarmentUniforms } from '../../three/garmentMaterial'
import { preloadModel } from '../../three/Garment'
import { token } from '../../motion/tokens'
import { CAMERA, dims } from '../stange/layout'
import { buehne, slotVon, useBuehne } from './state'
import { buehneApi } from './api'

/** Hakenspitze aller Teile auf der Bühne (Weltkoordinaten) */
const HANG_Y = 0.46
const ROD_R = 0.011

const smooth = (a: number, b: number, x: number) => THREE.MathUtils.smoothstep(x, a, b)

/** Drehung des Hauptteils über die Story: Seite → Rücken → Front, beim Schriftzug weiter, am Ende wieder vorn. */
const DREHUNG: [number, number][] = [
  [0, 0],
  [0.2, -0.5],
  [0.3, -0.5],
  [0.45, -Math.PI],
  [0.55, -Math.PI],
  [0.7, -2 * Math.PI + 0.45],
  [0.77, -2 * Math.PI + 0.45],
  [0.88, -2 * Math.PI - 0.7],
  [1, -2 * Math.PI],
]

export function drehungBei(p: number): number {
  for (let i = 1; i < DREHUNG.length; i++) {
    const [p1, r1] = DREHUNG[i]!
    const [p0, r0] = DREHUNG[i - 1]!
    if (p <= p1) return r0 + (r1 - r0) * smooth(p0, p1, p)
  }
  return DREHUNG[DREHUNG.length - 1]![1]
}

/** Weiche, runde Leuchtscheibe (für Ring- und Sockelschein) */
function glowTexture(): THREE.CanvasTexture {
  const c = document.createElement('canvas')
  c.width = c.height = 128
  const g = c.getContext('2d')!
  const grad = g.createRadialGradient(64, 64, 0, 64, 64, 64)
  grad.addColorStop(0, 'rgba(255,255,255,1)')
  grad.addColorStop(0.35, 'rgba(255,255,255,0.45)')
  grad.addColorStop(1, 'rgba(255,255,255,0)')
  g.fillStyle = grad
  g.fillRect(0, 0, 128, 128)
  const t = new THREE.CanvasTexture(c)
  t.colorSpace = THREE.SRGBColorSpace
  return t
}

/** Riesiger Schriftzug hinter dem Teil (Höhepunkt der Story). Text: Vereinsname. */
function schriftTexture(text: string): THREE.CanvasTexture {
  const c = document.createElement('canvas')
  c.width = 2048
  c.height = 512
  const g = c.getContext('2d')!
  g.fillStyle = '#ffffff'
  g.textAlign = 'center'
  g.textBaseline = 'middle'
  g.font = `400 380px Graduate, Rockwell, Georgia, serif`
  g.fillText(text, 1024, 270, 2000)
  const t = new THREE.CanvasTexture(c)
  t.colorSpace = THREE.SRGBColorSpace
  t.anisotropy = 4
  return t
}

function Ring() {
  const glow = useMemo(() => glowTexture(), [])
  return (
    <group position={[0, 0.76, -0.15]}>
      <mesh rotation-x={Math.PI / 2}>
        <torusGeometry args={[0.24, 0.011, 12, 96]} />
        <meshBasicMaterial color="#dfe8ff" toneMapped={false} />
      </mesh>
      <mesh rotation-x={Math.PI / 2} position-y={-0.025}>
        <torusGeometry args={[0.2, 0.006, 8, 96]} />
        <meshBasicMaterial color="#9fb3ff" toneMapped={false} />
      </mesh>
      <mesh rotation-x={-Math.PI / 2} scale={[1.4, 1.4, 1]}>
        <planeGeometry args={[0.8, 0.8]} />
        <meshBasicMaterial map={glow} color="#8fa5ff" transparent opacity={0.55} blending={THREE.AdditiveBlending} depthWrite={false} toneMapped={false} />
      </mesh>
      <mesh position={[0, -0.02, 0.05]}>
        <planeGeometry args={[1.1, 0.26]} />
        <meshBasicMaterial map={glow} color="#6f86ff" transparent opacity={0.35} blending={THREE.AdditiveBlending} depthWrite={false} toneMapped={false} />
      </mesh>
    </group>
  )
}

function Sockel() {
  const glow = useMemo(() => glowTexture(), [])
  const ref = useRef<THREE.Group>(null)
  // In der Story sinkt der Sockel aus dem Bild, das Teil löst sich davon
  useFrame(() => {
    const g = ref.current
    if (!g) return
    const weg = smooth(0.02, 0.16, buehne.p) * (1 - smooth(0.9, 1, buehne.p))
    g.position.y = -0.47 - weg * 0.5
    g.visible = weg < 0.98
  })
  return (
    <group ref={ref} position={[0, -0.47, 0]}>
      <mesh receiveShadow>
        <cylinderGeometry args={[0.3, 0.33, 0.05, 64]} />
        <meshStandardMaterial color="#10121c" roughness={0.35} metalness={0.6} />
      </mesh>
      <mesh position-y={0.026} rotation-x={Math.PI / 2}>
        <torusGeometry args={[0.3, 0.004, 8, 96]} />
        <meshBasicMaterial color="#b9c6ff" toneMapped={false} />
      </mesh>
      <mesh position-y={0.028} rotation-x={-Math.PI / 2}>
        <planeGeometry args={[0.9, 0.9]} />
        <meshBasicMaterial map={glow} color="#7d93ff" transparent opacity={0.4} blending={THREE.AdditiveBlending} depthWrite={false} toneMapped={false} />
      </mesh>
    </group>
  )
}

/** Lichtkegel, der in den Kapiteln auf das Teil zeigt */
function Kegel() {
  const ref = useRef<THREE.Mesh>(null)
  const mat = useRef<THREE.MeshBasicMaterial>(null)
  useFrame(() => {
    const p = buehne.p
    const k = smooth(0.24, 0.32, p) * (1 - smooth(0.66, 0.74, p))
    if (mat.current) mat.current.opacity = 0.09 * k
    if (ref.current) ref.current.visible = k > 0.01
  })
  return (
    <mesh ref={ref} position={[-0.55, 1.1, 0.6]} rotation={[0.35, 0, 0.62]}>
      <coneGeometry args={[0.55, 2.6, 48, 1, true]} />
      <meshBasicMaterial ref={mat} color="#ffffff" transparent opacity={0} blending={THREE.AdditiveBlending} depthWrite={false} side={THREE.DoubleSide} toneMapped={false} />
    </mesh>
  )
}

function Schriftzug({ portrait }: { portrait: boolean }) {
  const ref = useRef<THREE.Mesh>(null)
  const mat = useRef<THREE.MeshBasicMaterial>(null)
  const [tex, setTex] = useState(() => schriftTexture('RASCALS'))
  // Schrift erst nach dem Laden der Webfont zeichnen
  useEffect(() => {
    let weg = false
    document.fonts?.load('400 120px Graduate').then(() => {
      if (!weg) setTex(schriftTexture('RASCALS'))
    })
    return () => {
      weg = true
    }
  }, [])
  useEffect(() => () => tex.dispose(), [tex])
  useFrame(() => {
    const p = buehne.p
    const k = smooth(0.73, 0.8, p) * (1 - smooth(0.87, 0.92, p))
    if (mat.current) mat.current.opacity = 0.92 * k
    if (ref.current) {
      ref.current.visible = k > 0.01
      const s = (portrait ? 0.36 : 1) * (0.92 + 0.12 * smooth(0.73, 0.9, p))
      ref.current.scale.set(s, s, 1)
    }
  })
  return (
    <mesh ref={ref} position={[0, 0.12, -0.9]}>
      <planeGeometry args={[3.6, 0.9]} />
      <meshBasicMaterial ref={mat} map={tex} color="#f1eef6" transparent opacity={0} depthWrite={false} toneMapped={false} />
    </mesh>
  )
}

interface ItemProps {
  product: CatalogProduct
  index: number
  n: number
  aktiv: boolean
  portrait: boolean
  heroRef: React.MutableRefObject<THREE.Vector3>
}

function StageItem({ product, index, n, aktiv, portrait, heroRef }: ItemProps) {
  const group = useRef<THREE.Group>(null)
  const body = useRef<THREE.Group>(null)
  const uniforms = useMemo<GarmentUniforms>(() => createGarmentUniforms(), [])
  const d = useMemo(() => dims(product), [product])
  const [hookFit, setHookFit] = useState<HookFit | null>(null)
  const hangY = hookFit ? hookFit.top - 2 * 0.0019 - ROD_R : d.top
  const lod = aktiv ? 'detail' : 'rack'
  const spacing = portrait ? 0.56 : 0.66

  useFrame(({ clock }) => {
    const g = group.current
    const b = body.current
    if (!g || !b) return
    const slot = slotVon(index, buehne.pos, n)
    const a = Math.abs(slot)
    const p = buehne.p
    // Story: Nachbarn gehen nach außen ab, das Hauptteil kommt näher und kippt
    const nah = smooth(0.02, 0.2, p) * (1 - smooth(0.9, 1, p))
    const c = Math.max(0, 1 - a)
    const weg = nah * (1 - c)
    const x = slot * spacing * (1 + weg * 2.4)
    // in den Kapiteln kommt es noch näher (füllt fast die Bildhöhe), beim Rückweg wieder auf den Platz
    const naeher = smooth(0.28, 0.5, p) * (1 - smooth(0.86, 0.98, p))
    const z = -0.22 * a * a + c * (nah * (portrait ? 0.55 : 1.05) + naeher * (portrait ? 0.35 : 0.7))
    const y = HANG_Y + c * nah * (portrait ? 0.12 : 0.04) - weg * 0.1
    g.position.set(x + c * nah * (portrait ? 0 : 0.36), y, z)
    g.visible = a < 2.6 + weg * 2
    // ruhiges Schweben, beim Kippen etwas mehr Schräglage
    const t = clock.elapsedTime
    g.rotation.z = Math.sin(t * 0.7 + index * 1.7) * 0.012 - c * nah * 0.16
    g.rotation.x = c * nah * 0.06
    // zur Mitte gewandt; das Hauptteil dreht über die Story
    b.rotation.y = -slot * 0.42 + c * drehungBei(p)
    uniforms.uTime.value = t
    uniforms.uSway.value = 0.004
    uniforms.uWipeActive.value = 0
    if (c > 0.5) heroRef.current.set(g.position.x, g.position.y - d.height * 0.45, g.position.z)
  })

  const onClick = (e: ThreeEvent<MouseEvent>) => {
    e.stopPropagation()
    if (buehne.p > 0.03) return
    const slot = Math.round(slotVon(index, buehne.pos, n))
    if (slot !== 0) buehneApi.gehe(slot)
  }

  return (
    <group ref={group}>
      <group position-y={-hangY}>
        <Suspense fallback={null}>
          <HangingGarment product={product} lod={lod} uniforms={uniforms} bodyRef={body} pivotOnHook onHookFit={setHookFit} />
        </Suspense>
        <mesh position={[0, d.centerY, 0]} onClick={onClick}>
          <boxGeometry args={[0.36, d.height, 0.3]} />
          <meshBasicMaterial visible={false} />
        </mesh>
      </group>
    </group>
  )
}

/** Modul E: dunkle Bühne mit fünf Teilen in einer leicht gebogenen Reihe, nur das mittlere ist beleuchtet. */
export function StageScene({ items }: { items: CatalogProduct[] }) {
  const { camera, size } = useThree()
  const portrait = size.width < size.height
  const index = useBuehne((s) => s.index)
  const n = items.length
  const spot = useRef<THREE.SpotLight>(null)
  const target = useMemo(() => new THREE.Object3D(), [])
  const heroRef = useRef(new THREE.Vector3(0, 0, 0))

  // Kamera der Bühne; beim Verlassen wieder die der Stange
  useEffect(() => {
    camera.position.set(0, 0.1, portrait ? 4.6 : 3.55)
    camera.updateProjectionMatrix()
    return () => {
      camera.position.set(0, CAMERA.y, CAMERA.z)
      camera.updateProjectionMatrix()
    }
  }, [camera, portrait])

  // stageIn: Licht wandert auf das mittlere Teil
  useEffect(() => {
    const t = token('stageIn')
    buehne.licht = 0
    const tw = gsap.to(buehne, { licht: 1, duration: t.duration, ease: t.ease, delay: 0.1 })
    return () => {
      tw.kill()
    }
  }, [])

  // Nachbarn vorladen, damit der Wechsel ohne Nachladen auskommt
  useEffect(() => {
    if (!n) return
    for (const k of [-1, 1]) preloadModel(items[(index + k + n) % n]!.base, 'detail')
  }, [index, items, n])

  useFrame(() => {
    const s = spot.current
    if (!s) return
    const p = buehne.p
    const nah = smooth(0.02, 0.2, p) * (1 - smooth(0.9, 1, p))
    // Licht folgt dem Teil nach vorn; beim Schriftzug kurz heller
    s.intensity = 26 * buehne.licht * (1 + 0.35 * smooth(0.73, 0.82, p) * (1 - smooth(0.88, 0.94, p)))
    s.position.set(heroRef.current.x * 0.6 - 0.2, 2.1, 2.0 + nah * 0.8)
    target.position.copy(heroRef.current)
    target.updateMatrixWorld()
  })

  return (
    <>
      <Environment resolution={128} frames={1}>
        <color attach="background" args={['#020206']} />
        <Lightformer form="rect" intensity={0.9} position={[0, 1.2, -4]} rotation-y={Math.PI} scale={[7, 3, 1]} color="#8da0ff" />
        <Lightformer form="rect" intensity={0.07} position={[0, 2, 3]} scale={[5, 1.5, 1]} />
      </Environment>
      <ambientLight intensity={0.03} />
      {/* Kantenlicht von hinten links/rechts: die äußeren Teile bleiben Silhouetten mit schmalem Saum */}
      <directionalLight position={[-2.4, 1.4, -2.6]} intensity={2.4} color="#a9b8ff" />
      <directionalLight position={[2.4, 1.2, -2.6]} intensity={2.0} color="#c3ccff" />
      <primitive object={target} />
      <spotLight ref={spot} angle={0.3} penumbra={0.75} distance={9} decay={2} intensity={0} target={target} castShadow shadow-mapSize={[1024, 1024]} shadow-bias={-0.0004} />
      <Ring />
      <Sockel />
      <Kegel />
      <Schriftzug portrait={portrait} />
      {items.map((p, i) => (
        <StageItem key={p.id} product={p} index={i} n={n} aktiv={i === index} portrait={portrait} heroRef={heroRef} />
      ))}
    </>
  )
}
