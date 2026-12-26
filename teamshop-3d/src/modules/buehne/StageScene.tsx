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
import { anflugBei, flutBei, kegelBei, schriftBei } from './inhalt'

/** Hakenspitze aller Teile auf der Bühne (Weltkoordinaten) */
const HANG_Y = 0.55
const ROD_R = 0.011

const smooth = (a: number, b: number, x: number) => THREE.MathUtils.smoothstep(x, a, b)

/**
 * Drehung des Hauptteils über die Story. Kapitel 2 (Veredelung) zeigt die Seite mit dem Druck,
 * nie eine reine Seitenansicht; beim Schriftzug dreht es langsam weiter, am Ende steht es wieder vorn.
 */
export function drehKurve(p: CatalogProduct, portrait = false): [number, number][] {
  const hinten = p.prints.length > 0 && p.prints.every((d) => d.zone.startsWith('ruecken') || d.zone.startsWith('nacken'))
  const zwei = hinten ? -Math.PI + 0.35 : 0.35
  // Kapitel 3 (Bestellen): Dreiviertel von vorn
  const drei = hinten ? -2 * Math.PI + (portrait ? 0.75 : 0.9) : portrait ? -0.75 : -0.9
  const voll = -2 * Math.PI
  return [
    [0, 0],
    [0.13, -0.45],
    [0.27, -0.45],
    [0.34, zwei],
    [0.43, zwei],
    [0.5, drei],
    [0.56, drei],
    [0.64, voll + 0.4],
    [0.75, voll - 0.4],
    [0.96, voll],
  ]
}

export function drehungBei(kurve: [number, number][], p: number): number {
  for (let i = 1; i < kurve.length; i++) {
    const [p1, r1] = kurve[i]!
    const [p0, r0] = kurve[i - 1]!
    if (p <= p1) return r0 + (r1 - r0) * smooth(p0, p1, p)
  }
  return kurve[kurve.length - 1]![1]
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

/** Riesiger Schriftzug hinter dem Teil (Höhepunkt der Story). Text: Vereinsname; hochkant zweizeilig. */
function schriftTexture(zeilen: string[]): THREE.CanvasTexture {
  const c = document.createElement('canvas')
  c.width = 2048
  c.height = zeilen.length > 1 ? 2400 : 512
  const g = c.getContext('2d')!
  g.fillStyle = '#ffffff'
  g.textAlign = 'center'
  g.textBaseline = 'middle'
  const gr = zeilen.length > 1 ? 820 : 400
  g.font = `400 ${gr}px Graduate, Rockwell, Georgia, serif`
  zeilen.forEach((z, i) => g.fillText(z, 1024, zeilen.length > 1 ? 560 + i * 1390 : 280, 2040))
  const t = new THREE.CanvasTexture(c)
  t.colorSpace = THREE.SRGBColorSpace
  t.anisotropy = 4
  return t
}

function Ring() {
  const glow = useMemo(() => glowTexture(), [])
  const ref = useRef<THREE.Group>(null)
  const mats = useRef<THREE.MeshBasicMaterial[]>([])
  const basis = [1, 1, 0.55, 0.35]
  // In den Kapiteln ist der Ring weg (Video 3,2 s ff.), danach kommt er wieder
  useFrame(() => {
    const p = buehne.p
    // verschwindet schon mit dem ersten Scroll, vor der Flut
    const f = 1 - Math.max(flutBei(p), smooth(0, 0.08, p) * (1 - smooth(0.9, 0.98, p)))
    mats.current.forEach((m, i) => m && (m.opacity = basis[i]! * f))
    if (ref.current) ref.current.visible = f > 0.01
  })
  const setM = (i: number) => (m: THREE.MeshBasicMaterial | null) => {
    if (m) mats.current[i] = m
  }
  return (
    <group ref={ref} position={[0, 0.78, -0.15]}>
      <mesh rotation-x={Math.PI / 2}>
        <torusGeometry args={[0.24, 0.011, 12, 96]} />
        <meshBasicMaterial ref={setM(0)} color="#dfe8ff" transparent toneMapped={false} />
      </mesh>
      <mesh rotation-x={Math.PI / 2} position-y={-0.025}>
        <torusGeometry args={[0.2, 0.006, 8, 96]} />
        <meshBasicMaterial ref={setM(1)} color="#9fb3ff" transparent toneMapped={false} />
      </mesh>
      <mesh rotation-x={-Math.PI / 2} scale={[1.4, 1.4, 1]}>
        <planeGeometry args={[0.8, 0.8]} />
        <meshBasicMaterial ref={setM(2)} map={glow} color="#8fa5ff" transparent opacity={0.55} blending={THREE.AdditiveBlending} depthWrite={false} toneMapped={false} />
      </mesh>
      <mesh position={[0, -0.02, 0.05]}>
        <planeGeometry args={[1.1, 0.26]} />
        <meshBasicMaterial ref={setM(3)} map={glow} color="#6f86ff" transparent opacity={0.35} blending={THREE.AdditiveBlending} depthWrite={false} toneMapped={false} />
      </mesh>
    </group>
  )
}

const SOCKEL_Y = -0.46

function Sockel() {
  const glow = useMemo(() => glowTexture(), [])
  const ref = useRef<THREE.Group>(null)
  const koerper = useRef<THREE.MeshStandardMaterial>(null)
  const kante = useRef<THREE.MeshBasicMaterial>(null)
  const schein = useRef<THREE.MeshBasicMaterial>(null)
  // Mit dem ersten Scroll blendet der Sockel zusammen mit dem Licht aus (nur leicht absinkend)
  useFrame(() => {
    const g = ref.current
    if (!g) return
    const p = buehne.p
    const weg = smooth(0.0, 0.08, p) * (1 - smooth(0.9, 0.98, p))
    g.position.y = SOCKEL_Y
    g.visible = weg < 0.99
    if (koerper.current) koerper.current.opacity = 1 - weg
    if (kante.current) kante.current.opacity = 1 - weg
    if (schein.current) schein.current.opacity = 0.4 * (1 - smooth(0.0, 0.04, p) * (1 - smooth(0.9, 0.98, p)))
  })
  return (
    <group ref={ref} position={[0, SOCKEL_Y, 0]}>
      <mesh receiveShadow>
        <cylinderGeometry args={[0.3, 0.33, 0.05, 64]} />
        <meshStandardMaterial ref={koerper} color="#10121c" roughness={0.35} metalness={0.6} transparent />
      </mesh>
      <mesh position-y={0.026} rotation-x={Math.PI / 2}>
        <torusGeometry args={[0.3, 0.004, 8, 96]} />
        <meshBasicMaterial ref={kante} color="#b9c6ff" transparent toneMapped={false} />
      </mesh>
      <mesh position-y={0.028} rotation-x={-Math.PI / 2}>
        <planeGeometry args={[0.9, 0.9]} />
        <meshBasicMaterial ref={schein} map={glow} color="#7d93ff" transparent opacity={0.4} blending={THREE.AdditiveBlending} depthWrite={false} toneMapped={false} />
      </mesh>
    </group>
  )
}

/** Licht auf die Druckstelle in Kapitel 2: schmaler Spot von rechts oben und ein weicher Lichtfleck.
 * Der sichtbare Lichtkegel im Raum ist eine CSS-Ebene hinter der Leinwand (.buehne-kegel). */
function Drucklicht({ heroRef, portrait }: { heroRef: React.MutableRefObject<THREE.Vector3>; portrait: boolean }) {
  const punkt = useRef<THREE.SpotLight>(null)
  const fleck = useRef<THREE.Sprite>(null)
  const glow = useMemo(() => glowTexture(), [])
  const ziel = useMemo(() => new THREE.Object3D(), [])
  useFrame(() => {
    const s = kegelBei(buehne.p)
    const h = heroRef.current
    if (punkt.current) {
      punkt.current.intensity = (portrait ? 40 : 60) * s
      punkt.current.position.set(1.6, 1.5, 1.4)
      ziel.position.set(h.x, h.y + 0.07, h.z + 0.1)
      ziel.updateMatrixWorld()
    }
    if (fleck.current) {
      fleck.current.visible = s > 0.01
      fleck.current.position.set(h.x, h.y + 0.07, h.z + 0.16)
      ;(fleck.current.material as THREE.SpriteMaterial).opacity = 0.3 * s
    }
  })
  return (
    <>
      <spotLight ref={punkt} angle={0.1} penumbra={1} distance={8} decay={2} intensity={0} target={ziel} color="#fff1e6" />
      <primitive object={ziel} />
      <sprite ref={fleck} scale={[0.4, 0.4, 1]} renderOrder={5}>
        <spriteMaterial map={glow} color="#fff3ea" transparent opacity={0} blending={THREE.AdditiveBlending} depthWrite={false} toneMapped={false} />
      </sprite>
    </>
  )
}

function Schriftzug({ portrait }: { portrait: boolean }) {
  const ref = useRef<THREE.Mesh>(null)
  const mat = useRef<THREE.MeshBasicMaterial>(null)
  const zeilen = useMemo(() => (portrait ? ['RAS', 'CALS'] : ['RASCALS']), [portrait])
  const [tex, setTex] = useState(() => schriftTexture(zeilen))
  // Schrift neu zeichnen, sobald die Webfont geladen ist
  useEffect(() => {
    let weg = false
    document.fonts?.load('400 120px Graduate').then(() => {
      if (!weg) setTex(schriftTexture(zeilen))
    })
    return () => {
      weg = true
    }
  }, [zeilen])
  useEffect(() => () => tex.dispose(), [tex])
  useFrame(() => {
    const p = buehne.p
    const k = schriftBei(p)
    if (mat.current) mat.current.opacity = 0.5 * k
    if (ref.current) {
      ref.current.visible = k > 0.01
      const s = 0.94 + 0.1 * smooth(0.58, 0.77, p)
      ref.current.scale.set(s, s, 1)
    }
  })
  return (
    <mesh ref={ref} position={[0, portrait ? 0.18 : 0.1, -0.9]}>
      <planeGeometry args={portrait ? [1.5, 1.76] : [4.7, 1.18]} />
      <meshBasicMaterial ref={mat} map={tex} color="#ffd9cf" transparent opacity={0} depthWrite={false} toneMapped={false} />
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
  const kurve = useMemo(() => drehKurve(product, portrait), [product, portrait])
  const [hookFit, setHookFit] = useState<HookFit | null>(null)
  const hangY = hookFit ? hookFit.top - 2 * 0.0019 - ROD_R : d.top
  const lod = aktiv ? 'detail' : 'rack'
  const spacing = portrait ? 0.78 : 0.8
  // Nachschwingen nach dem Wechsel: gedämpfte Feder, angestoßen von der Geschwindigkeit der Reihe
  const feder = useRef({ last: Number.NaN, s: 0, v: 0 })

  useFrame(({ clock }, dtRaw) => {
    const g = group.current
    const b = body.current
    if (!g || !b) return
    const dt = Math.min(dtRaw, 0.05)
    const slot = slotVon(index, buehne.pos, n)
    const a = Math.abs(slot)
    const p = buehne.p
    // Story: Nachbarn gehen nach außen ab, das Hauptteil kommt näher und kippt leicht
    const nah = anflugBei(p)
    const c = Math.max(0, 1 - a)
    const weg = nah * (1 - c)
    const x = slot * spacing * (1 + weg * 2.2)
    // in den Kapiteln noch etwas näher; beim Schriftzug mittig vor der Schrift
    const naeher = smooth(0.28, 0.45, p) * (1 - smooth(0.76, 0.98, p))
    // Kapitel 2 (Veredelung): Nahaufnahme der Druckstelle
    const nahauf = smooth(0.29, 0.36, p) * (1 - smooth(0.43, 0.5, p))
    // Kapitel 3 (Bestellen): hochkant eigenes, näheres Bild statt der Rahmung aus Kapitel 1
    const kap3 = portrait ? smooth(0.46, 0.51, p) * (1 - smooth(0.56, 0.61, p)) : 0
    const z = -0.45 * a * a + c * (nah * (portrait ? 0.5 : 1.0) + naeher * (portrait ? 0.2 : 0.7) + nahauf * (portrait ? 0.9 : 0.45) + kap3 * 0.5)
    const y = HANG_Y + c * (nah * (portrait ? 0.14 : 0.05) - nahauf * (portrait ? 0.2 : 0.2) - schriftBei(p) * (portrait ? 0.12 : 0.17) - kap3 * 0.08) - weg * 0.1
    const seite = portrait ? 0 : 0.36 * (1 - schriftBei(p)) * (1 - 0.4 * nahauf)
    g.position.set(x + c * nah * seite, y, z)
    g.visible = a < 2.6 + weg * 2
    // Feder
    const f = feder.current
    const vel = Number.isNaN(f.last) || dt <= 0 ? 0 : (buehne.pos - f.last) / dt
    f.last = buehne.pos
    f.v += ((-vel * 0.045 - f.s) * 60 - f.v * 6) * dt
    f.s += f.v * dt
    const t = clock.elapsedTime
    g.rotation.z = Math.sin(t * 0.7 + index * 1.7) * 0.01 + THREE.MathUtils.clamp(f.s, -0.08, 0.08)
    // zur Mitte gewandt; das Hauptteil dreht über die Story
    b.rotation.y = -slot * 0.42 + c * drehungBei(kurve, p)
    uniforms.uTime.value = t
    uniforms.uSway.value = 0.004 + Math.min(0.012, Math.abs(f.v) * 0.05)
    uniforms.uWipeActive.value = 0
    // Silhouetten: Nachbarn behalten nur das Kantenlicht
    uniforms.uHell.value = THREE.MathUtils.lerp(0.08, 1, c * c)
    if (c > 0.5) heroRef.current.set(g.position.x, g.position.y - d.height * 0.45, g.position.z)
  })

  const onClick = (e: ThreeEvent<MouseEvent>) => {
    e.stopPropagation()
    if (useBuehne.getState().bewegt) return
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
  const dunkel = useMemo(() => {
    const n = parseInt((items[index]?.colorHex ?? '#ffffff').slice(1), 16)
    return 0.2126 * ((n >> 16) & 255) + 0.7152 * ((n >> 8) & 255) + 0.0722 * (n & 255) < 60
  }, [items, index])

  // Kamera der Bühne; beim Verlassen wieder die der Stange
  useEffect(() => {
    camera.position.set(0, 0.1, portrait ? 4.6 : 3.55)
    camera.updateProjectionMatrix()
    return () => {
      camera.rotation.z = 0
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

  const kante1 = useRef<THREE.DirectionalLight>(null)
  const kante2 = useRef<THREE.DirectionalLight>(null)
  const fuell = useRef<THREE.DirectionalLight>(null)
  const farben = useMemo(() => ({ kalt1: new THREE.Color('#a9b8ff'), kalt2: new THREE.Color('#c3ccff'), warm: new THREE.Color('#ffb59f') }), [])

  useFrame(() => {
    const s = spot.current
    if (!s) return
    const p = buehne.p
    const nah = anflugBei(p)
    // Licht folgt dem Teil nach vorn; beim Schriftzug kurz heller
    // dunkle Teile brauchen mehr Licht, um sich klar von den Silhouetten abzuheben
    s.intensity = (portrait ? 30 : 40) * (dunkel ? 1.4 : 1) * buehne.licht * (1 + 0.3 * schriftBei(p)) * (1 - (portrait ? 0.2 : 0.3) * nah)
    s.angle = portrait ? 0.16 + 0.08 * nah : 0.22
    s.position.set(heroRef.current.x * 0.6 - 0.2, 2.1, 2.0 + nah * 0.8)
    target.position.copy(heroRef.current)
    target.updateMatrixWorld()
    // Kantenlicht wird auf Rot warm, damit der Stoff nicht bläulich wirkt
    const f = flutBei(p)
    // Bild kippt in den Kapiteln leicht (wie die Dose im Video); Haken und Teil bleiben senkrecht zueinander
    const naeher = smooth(0.28, 0.45, p) * (1 - smooth(0.58, 0.66, p))
    camera.rotation.z = -0.06 * naeher
    kante1.current?.color.copy(farben.kalt1).lerp(farben.warm, f)
    kante2.current?.color.copy(farben.kalt2).lerp(farben.warm, f)
    // weiches Fülllicht von vorn in der Flutfarbe: keine ausgebrannten Schultern über schwarzem Saum
    if (fuell.current) fuell.current.intensity = (portrait ? 1 : 0.7) * f
  })

  return (
    <>
      <Environment resolution={128} frames={1}>
        <color attach="background" args={['#020206']} />
        <Lightformer form="rect" intensity={0.9} position={[0, 1.2, -4]} rotation-y={Math.PI} scale={[7, 3, 1]} color="#8da0ff" />
      </Environment>
      <ambientLight intensity={0.03} />
      {/* Kantenlicht von hinten links/rechts: die äußeren Teile bleiben Silhouetten mit schmalem Saum */}
      <directionalLight ref={kante1} position={[-2.4, 1.4, -2.6]} intensity={5} color="#a9b8ff" />
      <directionalLight ref={kante2} position={[2.4, 1.2, -2.6]} intensity={4.2} color="#c3ccff" />
      <directionalLight ref={fuell} position={[0.4, 0.3, 3]} intensity={0} color="#ffb7a6" />
      <primitive object={target} />
      <spotLight ref={spot} angle={portrait ? 0.16 : 0.22} penumbra={0.75} distance={9} decay={2} intensity={0} target={target} castShadow shadow-mapSize={[1024, 1024]} shadow-bias={-0.0004} />
      <Ring />
      <Sockel />
      <Drucklicht heroRef={heroRef} portrait={portrait} />
      <Schriftzug key={portrait ? 'hoch' : 'quer'} portrait={portrait} />
      {items.map((p, i) => (
        <StageItem key={p.id} product={p} index={i} n={n} aktiv={i === index} portrait={portrait} heroRef={heroRef} />
      ))}
    </>
  )
}
