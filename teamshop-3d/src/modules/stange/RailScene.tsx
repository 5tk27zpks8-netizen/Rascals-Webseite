import { Suspense, useEffect, useMemo, useRef, useState } from 'react'
import { useFrame, useThree, type ThreeEvent } from '@react-three/fiber'
import * as THREE from 'three'
import gsap from 'gsap'
import type { CatalogProduct } from '../../data/catalog'
import { byId, variantsOf } from '../../data/catalog'
import { HangingGarment, type HookFit } from '../../three/HangingGarment'
import { createGarmentUniforms, type GarmentUniforms } from '../../three/garmentMaterial'
import { LAYER_HINTEN, setLayer } from '../../three/DimCompositor'
import { preloadModel } from '../../three/Garment'
import { motion, physics, prefersReducedMotion, token } from '../../motion/tokens'
import { useRouter } from '../../lib/router'
import { useStange } from './state'
import { CAMERA, dims, RAIL_Y, SHIFT, SPACING } from './layout'
import { VariantLabels } from './VariantLabels'
import { nachbar } from './nachbar'

/** Fortlaufende Werte je Teil (werden von GSAP und der Physik geschrieben, React rendert dafür nicht neu). */
export interface Anim {
  turn: number
  shift: number
  f: number
  slide: number
  swing: number
  swingV: number
  spin: number
  spinV: number
  wipe: number
}

const newAnim = (): Anim => ({ turn: 0, shift: 0, f: 0, slide: 0, swing: 0, swingV: 0, spin: 0, spinV: 0, wipe: 0 })

/** Von außen (Tastatur, Knöpfe) steuerbar */
export const railApi = {
  centerOn: (_i: number) => {},
  spinTo: (_back: boolean) => {},
  zoom: (_on: boolean) => {},
  wipeTo: (_id: string) => {},
}

const reduced = () => prefersReducedMotion()

interface Props {
  items: CatalogProduct[]
  dim: { current: number }
}

export function RailScene({ items, dim }: Props) {
  const { camera, gl, size, viewport } = useThree()
  const anims = useRef(new Map<string, Anim>())
  const anim = (id: string) => {
    let a = anims.current.get(id)
    if (!a) {
      a = newAnim()
      anims.current.set(id, a)
    }
    return a
  }
  const rail = useRef({ offset: 0, vel: 0, target: null as number | null, down: false, dragging: false, startX: 0, lastX: 0, lastT: 0, moved: 0 })
  const zoomRef = useRef({ z: 1, px: 0.5, py: 0.5 })
  const swapRef = useRef<{ from: string; to: string } | null>(null)
  const wipeRef = useRef<{ to: string } | null>(null)
  const n = items.length
  const vp = viewport.getCurrentViewport(camera, new THREE.Vector3(0, 0, 0))
  const worldPerPx = vp.width / size.width
  const portrait = size.width < size.height
  const portraitRef = useRef(portrait)
  portraitRef.current = portrait

  // Hochformat: Kamera weiter zurück, damit mehrere Teile an der Stange sichtbar bleiben
  useEffect(() => {
    const aspect = size.width / size.height
    camera.position.z = CAMERA.z * Math.max(1, Math.pow(0.85 / aspect, 0.6))
    camera.updateProjectionMatrix()
  }, [camera, size])

  const indexOf = (id: string | null) => (id ? items.findIndex((p) => p.id === id) : -1)
  const slotX = (i: number) => (i - (n - 1) / 2) * SPACING
  // Quer: Stange nur so weit verschieben, bis das letzte Teil am Bildrand steht (keine leere Bildhälfte).
  // Hochformat: bis zur Mitte, weil dort das mittlere Teil von selbst zur Front dreht.
  const limit = portrait ? Math.max(0, ((n - 1) / 2) * SPACING) : Math.max(0, (n / 2) * SPACING - vp.width / 2 + SPACING * 0.35)
  const ziehbar = limit >= SPACING * 0.5
  useEffect(() => {
    useStange.setState({ ziehbar })
  }, [ziehbar])

  // ------------------------------------------------------------ Hover-Welle: Drehen + Nachbarn rücken
  const aktiv = useStange((s) => s.aktiv)
  const phase = useStange((s) => s.phase)
  useEffect(() => {
    if (phase !== 'stange') return
    const t = token('hoverTurn')
    const sh = token('neighbourShift')
    items.forEach((p, j) => {
      const a = anim(p.id)
      const on = aktiv === j
      gsap.to(a, { turn: on ? 1 : 0, duration: t.duration, ease: t.ease, overwrite: 'auto' })
      const s = aktiv === null || on ? 0 : Math.sign(j - aktiv) * SHIFT
      gsap.to(a, { shift: s, duration: sh.duration, ease: sh.ease, delay: aktiv === null ? 0 : Math.abs(j - aktiv) * physics.waveStagger, overwrite: 'auto' })
    })
  }, [aktiv, phase, items])  

  // ------------------------------------------------------------ Route → Flug, Wechsel, Rückflug
  const route = useRouter((s) => s.route)
  useEffect(() => {
    const st = useStange.getState()
    const routeId = route.name === 'produkt' ? route.id : null
    if (routeId && indexOf(routeId) < 0) return
    if (routeId && (st.phase === 'stange' || st.phase === 'schliessen')) open(routeId)
    else if (routeId && st.phase === 'detail' && st.detailId && st.detailId !== routeId) swap(st.detailId, routeId)
    else if (!routeId && (st.phase === 'detail' || st.phase === 'oeffnen' || st.phase === 'wechsel')) close()
  }, [route, items]) // eslint-disable-line react-hooks/exhaustive-deps

  function open(id: string) {
    const i = indexOf(id)
    const a = anim(id)
    gsap.killTweensOf(a)
    preloadModel(byId.get(id)!.base, 'detail')
    useStange.setState({ phase: 'oeffnen', detailId: id, infoSichtbar: false, ruecken: false, zoom: false, aktiv: i })
    // Referenz: die übrigen Teile verblassen an ihrem Platz, die Stange bleibt stehen
    const fl = token('flight')
    const dm = token('dimOthers')
    let infoDone = false
    gsap.to(a, { turn: 1, shift: 0, duration: token('hoverTurn').duration, ease: 'power3.out' })
    // Die Reihe wird erst im Lauf des Flugs unscharf, nicht schon davor (Referenz: Mitte des Flugs)
    gsap.to(dim, { current: 1, duration: dm.duration, ease: 'power2.inOut', delay: fl.duration * 0.25, overwrite: true })
    gsap.to(a, {
      f: 1,
      duration: fl.duration,
      ease: fl.ease,
      onUpdate() {
        if (!infoDone && this.progress() >= motion.infoIn.startAt) {
          infoDone = true
          useStange.setState({ infoSichtbar: true })
        }
      },
      onComplete: () => {
        // Kleidung hängt nie starr: nach der Landung schwingt das Teil leicht nach
        a.swingV = 0.6
        useStange.setState({ phase: 'detail', infoSichtbar: true })
      },
    })
    // übrige Teile lösen sich aus der Hover-Stellung
    // Hochformat: Nachbarn rücken zurück, damit die unscharfe Stange hinter dem Teil sichtbar bleibt
    items.forEach((p) => p.id !== id && gsap.to(anim(p.id), portraitRef.current ? { turn: 0, shift: 0, duration: 0.4 } : { turn: 0, duration: 0.4 }))
  }

  function close() {
    const st = useStange.getState()
    const id = st.detailId
    if (!id) return
    const a = anim(id)
    gsap.killTweensOf(a)
    gsap.killTweensOf(zoomRef.current)
    zoomRef.current.z = 1
    useStange.setState({ phase: 'schliessen', infoSichtbar: false, zoom: false })
    const fl = token('flight')
    gsap.to(dim, { current: 0, duration: fl.duration * 0.8, ease: 'power2.inOut', overwrite: true })
    gsap.to(a, { spin: Math.round(a.spin / (2 * Math.PI)) * 2 * Math.PI, wipe: 0, duration: fl.duration * 0.6, ease: 'power2.out' })
    // Rückflug: die Drehung ins Profil beginnt früh und ist zur Landung fertig (expo.inOut ist bei 55 % schon zu ~70 % zurück)
    // Hochformat: das Teil landet in der Mitte und zeigt dort ohnehin die Front – keine Drehung hin und zurück
    if (!portraitRef.current) gsap.to(a, { turn: 0, duration: 0.4, ease: 'power2.inOut', delay: fl.duration * 0.15 })
    // Die Reihe hält um den Zielplatz eine Lücke frei, bis das Teil wieder hängt (auch nach Wechseln im Detail)
    const i = indexOf(id)
    items.forEach((p, j) => {
      if (j === i) return
      const an = anim(p.id)
      gsap.to(an, { shift: Math.sign(j - i) * SHIFT, f: 0, wipe: 0, duration: 0.3, ease: 'power2.out', overwrite: 'auto' })
      // Die Lücke schließt sich schon, während das Teil einschwebt (überlappend: zur Landung ist sie zu; expo.inOut ist bei 70 % schon fast am Platz)
      gsap.to(an, { shift: 0, duration: 0.35, ease: 'power2.inOut', delay: fl.duration * 0.42 })
    })
    gsap.to(a, {
      f: 0,
      slide: 0,
      shift: 0,
      duration: fl.duration,
      ease: fl.ease,
      onComplete: () => {
        a.spin = 0
        useStange.setState({ phase: 'stange', detailId: null, aktiv: null, ruecken: false })
      },
    })
  }

  function swap(fromId: string, toId: string) {
    const a = anim(fromId)
    const b = anim(toId)
    const dir = indexOf(toId) > indexOf(fromId) ? 1 : -1
    swapRef.current = { from: fromId, to: toId }
    gsap.killTweensOf(a)
    gsap.killTweensOf(b)
    zoomRef.current.z = 1
    preloadModel(byId.get(toId)!.base, 'detail')
    useStange.setState({ phase: 'wechsel', detailId: toId, infoSichtbar: false, ruecken: false, zoom: false })
    const rm = reduced()
    const turnD = rm ? 0.01 : 0.45
    const slideD = rm ? 0.2 : 0.7
    const tl = gsap.timeline({
      onComplete: () => {
        a.f = 0
        a.slide = 0
        a.turn = 0
        a.spin = 0
        swapRef.current = null
        b.swingV = -0.5 * dir
        useStange.setState({ phase: 'detail', infoSichtbar: true, aktiv: indexOf(toId) })
      },
    })
    // altes Teil dreht zur Kante und gleitet hinaus, Stange zieht unscharf vorbei, neues kommt und dreht zur Front
    tl.to(a, { turn: 0, spin: Math.round(a.spin / (2 * Math.PI)) * 2 * Math.PI, duration: turnD, ease: 'power3.in' }, 0)
    tl.to(a, { slide: -dir, duration: slideD, ease: 'power3.inOut' }, turnD * 0.4)
    tl.add(() => centerOn(indexOf(toId), slideD), turnD * 0.4)
    tl.set(b, { f: 1, slide: dir, turn: 0, spin: 0, wipe: 0, shift: 0 }, 0)
    tl.to(b, { slide: 0, duration: slideD, ease: 'power3.inOut' }, turnD * 0.6)
    tl.to(b, { turn: 1, duration: turnD, ease: 'power3.out' }, turnD * 0.6 + slideD * 0.55)
    tl.add(() => useStange.setState({ infoSichtbar: true }), turnD * 0.6 + slideD * 0.65)
  }

  function centerOn(i: number, duration = 0.6) {
    if (i < 0) return
    const r = rail.current
    r.vel = 0
    r.target = null
    // Am Rand bleibt die Stange an der Grenze stehen, statt eine leere Fläche zu zeigen
    const offset = THREE.MathUtils.clamp(-slotX(i), -limit, limit)
    gsap.to(r, { offset, duration: reduced() ? 0.01 : duration, ease: 'power3.inOut', overwrite: true })
  }

  function spinTo(back: boolean) {
    const id = useStange.getState().detailId
    if (!id) return
    const a = anim(id)
    a.spinV = 0
    const base = Math.round(a.spin / (2 * Math.PI)) * 2 * Math.PI
    useStange.setState({ ruecken: back })
    gsap.to(a, { spin: base + (back ? Math.PI : 0), duration: reduced() ? 0.01 : 0.6, ease: 'power3.inOut', overwrite: true })
  }

  function setZoom(on: boolean) {
    useStange.setState({ zoom: on })
    gsap.to(zoomRef.current, { z: on ? 1.9 : 1, duration: reduced() ? 0.01 : 0.5, ease: 'power3.inOut' })
  }

  function wipeTo(toId: string) {
    const st = useStange.getState()
    const id = st.detailId
    if (!id || id === toId || wipeRef.current) return
    const a = anim(id)
    wipeRef.current = { to: toId }
    useStange.setState({ wipeZiel: toId })
    const v = token('variant')
    a.wipe = 0
    gsap.to(a, {
      wipe: 1,
      duration: v.duration,
      ease: v.ease,
      onComplete: () => {
        wipeRef.current = null
        // Farbe ist durchgelaufen: Variante wird zum Teil an dieser Stelle (eigene Adresse)
        const b = anim(toId)
        Object.assign(b, { ...a, wipe: 0 })
        a.f = 0
        a.wipe = 0
        a.turn = 0
        useStange.setState({ detailId: toId, wipeZiel: null })
        useRouter.getState().navigate({ name: 'produkt', id: toId }, { replace: true })
      },
    })
  }

  railApi.centerOn = (i) => centerOn(i)
  railApi.spinTo = spinTo
  railApi.zoom = setZoom
  railApi.wipeTo = wipeTo

  useEffect(() => {
    window.__stangeZeige = (id) => {
      const i = items.findIndex((p) => p.id === id)
      if (i >= 0) centerOn(i, 0.01)
      return i >= 0
    }
    window.__stangePunkt = (id) => {
      const i = items.findIndex((p) => p.id === id)
      if (i < 0) return null
      const v = new THREE.Vector3(slotX(i) + rail.current.offset, RAIL_Y - 0.4, 0).project(camera)
      return { x: ((v.x + 1) / 2) * size.width, y: ((1 - v.y) / 2) * size.height }
    }
    return () => {
      window.__stangeZeige = undefined
      window.__stangePunkt = undefined
    }
  })

  // ------------------------------------------------------------ Ziehen, Wischen, Rad
  useEffect(() => {
    const el = gl.domElement
    const r = rail.current
    const onDown = (e: PointerEvent) => {
      r.down = true
      r.dragging = false
      r.startX = r.lastX = e.clientX
      r.lastT = performance.now()
      r.moved = 0
      r.target = null
      gsap.killTweensOf(r)
      const st = useStange.getState()
      if (st.zoom) {
        zoomRef.current.px = e.clientX / size.width
        zoomRef.current.py = e.clientY / size.height
      }
    }
    const onMove = (e: PointerEvent) => {
      const st = useStange.getState()
      if (st.zoom) {
        zoomRef.current.px = e.clientX / size.width
        zoomRef.current.py = e.clientY / size.height
      }
      if (!r.down) return
      const now = performance.now()
      const dx = e.clientX - r.lastX
      const dt = Math.max(1, now - r.lastT) / 1000
      r.lastX = e.clientX
      r.lastT = now
      r.moved += Math.abs(dx)
      if (r.moved > 6) r.dragging = true
      if (!r.dragging) return
      if (st.phase === 'detail' && st.detailId && !st.zoom) {
        const a = anim(st.detailId)
        a.spin += dx * 0.011
        a.spinV = (dx * 0.011) / dt
        gsap.killTweensOf(a, 'spin')
      } else if (st.phase === 'stange') {
        const over = Math.abs(r.offset) > limit ? 0.35 : 1
        r.offset += dx * worldPerPx * over
        r.vel = (dx * worldPerPx) / dt
        if (useStange.getState().aktiv !== null) useStange.setState({ aktiv: null })
      }
    }
    const onUp = () => {
      r.down = false
      setTimeout(() => (r.dragging = false), 0)
    }
    let wheelAcc = 0
    let wheelLock = 0
    const onWheel = (e: WheelEvent) => {
      const st = useStange.getState()
      if (st.phase === 'detail' && st.detailId && !st.zoom) {
        // Scrollen im Detail blättert zum nächsten Teil (gesperrt, bis der Wechsel läuft)
        e.preventDefault()
        const now = performance.now()
        if (now < wheelLock) return
        wheelAcc += Math.abs(e.deltaX) > Math.abs(e.deltaY) ? e.deltaX : e.deltaY
        if (Math.abs(wheelAcc) > 60) {
          const to = nachbar(items, st.detailId, wheelAcc > 0 ? 1 : -1)
          wheelAcc = 0
          wheelLock = now + 900
          if (to) useRouter.getState().navigate({ name: 'produkt', id: to }, { replace: true })
        }
        return
      }
      if (st.phase === 'stange') {
        e.preventDefault()
        const d = Math.abs(e.deltaX) > Math.abs(e.deltaY) ? e.deltaX : e.deltaY
        r.offset -= d * worldPerPx * 0.6
        r.vel = -d * worldPerPx * 12
        r.target = null
        gsap.killTweensOf(r)
      }
    }
    el.addEventListener('pointerdown', onDown)
    window.addEventListener('pointermove', onMove)
    window.addEventListener('pointerup', onUp)
    window.addEventListener('pointercancel', onUp)
    el.addEventListener('wheel', onWheel, { passive: false })
    return () => {
      el.removeEventListener('pointerdown', onDown)
      window.removeEventListener('pointermove', onMove)
      window.removeEventListener('pointerup', onUp)
      window.removeEventListener('pointercancel', onUp)
      el.removeEventListener('wheel', onWheel)
    }
  }, [gl, size, worldPerPx, limit, items])  

  // ------------------------------------------------------------ Physik je Bild
  const coarse = useMemo(() => typeof window !== 'undefined' && window.matchMedia?.('(pointer: coarse)').matches, [])
  useFrame((_, dtRaw) => {
    const dt = Math.min(dtRaw, 1 / 20)
    const r = rail.current
    const st = useStange.getState()
    if (!r.down && st.phase === 'stange') {
      // Trägheit mit Abklingen, Gummiband an den Enden, dann Einrasten auf ein Teil
      r.offset += r.vel * dt
      r.vel *= Math.pow(1 - physics.dragFriction, dt)
      if (Math.abs(r.offset) > limit) {
        const edge = Math.sign(r.offset) * limit
        r.offset += (edge - r.offset) * Math.min(1, dt * 10)
        r.vel *= 0.8
      }
      if (Math.abs(r.vel) < 0.05 && !gsap.isTweening(r)) {
        const i = Math.round(-r.offset / SPACING + (n - 1) / 2)
        const target = THREE.MathUtils.clamp(-slotX(Math.min(n - 1, Math.max(0, i))), -limit, limit)
        r.offset += (target - r.offset) * Math.min(1, dt * 6)
      }
    }
    const mitte = Math.min(n - 1, Math.max(0, Math.round(-r.offset / SPACING + (n - 1) / 2)))
    if (mitte !== st.mitte) useStange.setState({ mitte })
    // Touch: das Teil in der Mitte dreht von selbst zur Front, sobald die Stange ruht
    if (coarse && st.phase === 'stange' && !r.down && Math.abs(r.vel) < 0.05 && st.aktiv !== mitte) useStange.setState({ aktiv: mitte })

    // Pendeln: Ziel folgt der Geschwindigkeit, gedämpfte Feder, höchstens 4°
    const max = THREE.MathUtils.degToRad(physics.maxSwingDeg)
    const target = THREE.MathUtils.clamp(-r.vel * 0.12, -max, max)
    for (const p of items) {
      const a = anim(p.id)
      const k = 38
      const c = 5.5
      a.swingV += ((target - a.swing) * k - a.swingV * c) * dt
      a.swing = THREE.MathUtils.clamp(a.swing + a.swingV * dt, -max, max)
    }
    // Detail: Nachdrehen mit Trägheit, Einrasten auf Front/Rücken
    if (st.detailId && (st.phase === 'detail') && !r.down) {
      const a = anim(st.detailId)
      if (!gsap.isTweening(a)) {
        a.spin += a.spinV * dt
        a.spinV *= Math.pow(0.04, dt)
        if (Math.abs(a.spinV) < 1.2) {
          const snap = Math.round(a.spin / Math.PI) * Math.PI
          a.spin += (snap - a.spin) * Math.min(1, dt * 7)
          const back = Math.round(a.spin / Math.PI) % 2 !== 0
          if (back !== st.ruecken) useStange.setState({ ruecken: back })
        }
      }
    }
  })

  return (
    <group>
      <Rod />
      {items.map((p, i) => (
        <RailItem
          key={p.id}
          product={p}
          index={i}
          anim={anim(p.id)}
          rail={rail}
          zoomRef={zoomRef}
          swapRef={swapRef}
          wipeRef={wipeRef}
          portrait={portrait}
          vp={vp}
          slotX={slotX(i)}
        />
      ))}
    </group>
  )
}

const ROD_R = 0.011

function Rod() {
  const mat = useMemo(() => new THREE.MeshStandardMaterial({ color: '#c9ccd4', metalness: 1, roughness: 0.32 }), [])
  const g = useRef<THREE.Group>(null)
  // In der Detailansicht gehört die Stange zum unscharfen Hintergrund
  const hinten = useStange((s) => s.phase !== 'stange')
  useEffect(() => {
    if (g.current) setLayer(g.current, hinten ? LAYER_HINTEN : 0)
  }, [hinten])
  return (
    <group ref={g} position={[0, RAIL_Y, 0]}>
      <mesh rotation-z={Math.PI / 2} material={mat}>
        <cylinderGeometry args={[ROD_R, ROD_R, 12, 20]} />
      </mesh>
    </group>
  )
}

interface ItemProps {
  product: CatalogProduct
  index: number
  anim: Anim
  rail: React.RefObject<{ offset: number; dragging: boolean }>
  zoomRef: React.RefObject<{ z: number; px: number; py: number }>
  swapRef: React.RefObject<{ from: string; to: string } | null>
  wipeRef: React.RefObject<{ to: string } | null>
  portrait: boolean
  vp: { width: number; height: number }
  slotX: number
}

function RailItem({ product, index, anim: a, rail, zoomRef, swapRef, wipeRef, portrait, vp, slotX }: ItemProps) {
  const group = useRef<THREE.Group>(null)
  const body = useRef<THREE.Group>(null)
  const uniforms = useMemo<GarmentUniforms>(() => createGarmentUniforms(), [])
  const d = useMemo(() => dims(product), [product])
  // Haken hängt mit der Innenseite seines Bogens auf der Stange (Drahtstärke 1,9 mm, Stange 11 mm)
  const [hookFit, setHookFit] = useState<HookFit | null>(null)
  const hangY = hookFit ? hookFit.top - 2 * 0.0019 - ROD_R : d.top
  const detailId = useStange((s) => s.detailId)
  const phase = useStange((s) => s.phase)
  const wipeZiel = useStange((s) => s.wipeZiel)
  const isDetail = detailId === product.id
  const wipeProduct = isDetail && wipeZiel ? byId.get(wipeZiel) ?? null : null
  const navigate = useRouter((s) => s.navigate)
  const lod = isDetail && phase !== 'stange' ? 'detail' : 'rack'
  const tmp = useMemo(() => ({ v: new THREE.Vector3() }), [])
  const layerRef = useRef(-1)
  const frameRef = useRef(0)
  // Der Haken wird nachgeladen: dann die Ebene sofort neu setzen, nicht erst nach 30 Bildern
  useEffect(() => {
    layerRef.current = -1
  }, [hookFit])

  useFrame(({ clock }) => {
    const g = group.current
    const b = body.current
    if (!g || !b) return
    const r = rail.current!
    const z = zoomRef.current!
    // Platz an der Stange
    const rx = slotX + r.offset + a.shift
    // Platz im Detail: links neben der Info (Hochformat: oben mittig)
    const target = portrait ? 0.4 : 0.7
    let s = (target * vp.height) / d.height
    if (portrait) s = Math.min(s, (vp.width * 0.9) / 0.7)
    const zf = a.f > 0.5 ? z.z : 1
    const sd = s * zf
    const cx = portrait ? 0 : -vp.width * 0.17
    const cy = portrait ? vp.height * 0.175 : 0.02
    const panX = (0.5 - z.px) * vp.width * 0.9 * (zf - 1)
    const panY = (z.py - 0.5) * vp.height * 0.9 * (zf - 1)
    const dx = cx + a.slide * vp.width * 0.75 + panX
    const dy = cy + sd * (d.top - d.centerY) + panY
    const e = a.f
    tmp.v.set(THREE.MathUtils.lerp(rx, dx, e), THREE.MathUtils.lerp(RAIL_Y, dy, e), Math.sin(Math.PI * e) * 0.35 + e * 0.15)
    g.position.copy(tmp.v)
    g.scale.setScalar(THREE.MathUtils.lerp(1, sd, e))
    g.rotation.z = a.swing * (1 - 0.6 * e)
    // Profil (−90°) ↔ Front; im Detail zusätzlich die Drehung durch Ziehen
    b.rotation.y = -Math.PI / 2 * (1 - a.turn) + a.spin
    // An der Stange wirken gefüllte Teile im Profil zu dick: Tiefe dort auf gut die Hälfte, zur Front hin voll
    b.scale.z = THREE.MathUtils.lerp(0.5, 1, a.turn)
    uniforms.uTime.value = clock.elapsedTime
    uniforms.uSway.value = Math.min(0.02, Math.abs(a.swingV) * 0.01) * (1 - e)
    if (wipeRef.current && isDetail) {
      uniforms.uWipeActive.value = 1
      uniforms.uWipe.value = a.wipe
    } else uniforms.uWipeActive.value = 0
    // Ebene: Im Detail bleiben nur das gewählte Teil (und das beim Wechsel hinausgleitende) scharf
    const sw = swapRef.current
    const front = phase === 'stange' || isDetail || sw?.from === product.id || sw?.to === product.id
    const layer = front ? 0 : LAYER_HINTEN
    // Ebene bei Wechsel setzen und zur Sicherheit alle 30 Bilder (nachgeladene Teile wie der Haken);
    // ein Bildzähler statt der Uhr, damit es auch bei sehr niedriger Bildrate greift
    frameRef.current++
    if (layer !== layerRef.current || frameRef.current % 30 === 0) {
      g.traverse((o) => o.layers.set(layer))
      layerRef.current = layer
    }
  })

  const onOver = (e: ThreeEvent<PointerEvent>) => {
    if (e.pointerType !== 'mouse') return
    e.stopPropagation()
    if (useStange.getState().phase !== 'stange' || rail.current?.dragging) return
    clearTimeout(outTimer)
    useStange.getState().setAktiv(index)
    preloadModel(product.base, 'detail')
  }
  const onOut = (e: ThreeEvent<PointerEvent>) => {
    if (e.pointerType !== 'mouse') return
    clearTimeout(outTimer)
    outTimer = window.setTimeout(() => {
      if (useStange.getState().aktiv === index) useStange.getState().setAktiv(null)
    }, 90)
  }
  const onClick = (e: ThreeEvent<MouseEvent>) => {
    e.stopPropagation()
    if (rail.current?.dragging || useStange.getState().phase !== 'stange') return
    navigate({ name: 'produkt', id: product.id })
  }

  const variants = useMemo(() => variantsOf(product), [product])

  return (
    <group ref={group}>
      <group position-y={-hangY}>
        {!d.hasHook && <Schlaufe top={d.top} />}
        <Suspense fallback={null}>
          <HangingGarment product={product} lod={lod} uniforms={uniforms} wipeTo={wipeProduct} bodyRef={body} pivotOnHook onHookFit={setHookFit} />
        </Suspense>
        <mesh position={[0, d.centerY, 0]} onPointerOver={onOver} onPointerOut={onOut} onClick={onClick}>
          <boxGeometry args={[0.24, d.height, 0.3]} />
          <meshBasicMaterial visible={false} />
        </mesh>
      </group>
      {isDetail && variants.length > 1 && phase === 'detail' && !portrait && <VariantLabels product={product} variants={variants} height={d.height} />}
    </group>
  )
}

let outTimer = 0

/** Kurze Schlaufe mit Clip für Teile ohne Bügel (Caps, Mützen, Accessoires). */
function Schlaufe({ top }: { top: number }) {
  const mat = useMemo(() => new THREE.MeshStandardMaterial({ color: '#c9ccd4', metalness: 1, roughness: 0.3 }), [])
  const len = 0.12
  return (
    <group position-y={top}>
      <mesh position-y={-len / 2} material={mat}>
        <cylinderGeometry args={[0.0016, 0.0016, len, 6]} />
      </mesh>
      <mesh position-y={-len} material={mat}>
        <boxGeometry args={[0.018, 0.012, 0.006]} />
      </mesh>
    </group>
  )
}
