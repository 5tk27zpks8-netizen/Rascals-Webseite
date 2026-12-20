import { useEffect, useMemo, useRef } from 'react'
import { useFrame, useThree, type ThreeEvent } from '@react-three/fiber'
import * as THREE from 'three'
import gsap from 'gsap'
import type { CatalogProduct } from '../../data/catalog'
import { motion, token } from '../../motion/tokens'
import { useStange } from './state'
import { railApi } from './RailScene'

/** Stoffetikett als Textur: Farbfeld, kurzer Name, Rand (aktuelle Farbe mit roter Kante). */
function labelTexture(p: CatalogProduct, current: boolean, name: string): THREE.CanvasTexture {
  const c = document.createElement('canvas')
  c.width = 192
  c.height = 256
  const g = c.getContext('2d')!
  g.fillStyle = '#f6f4ee'
  g.fillRect(0, 0, 192, 256)
  // Webkante oben mit Öse
  g.fillStyle = '#e3dfd4'
  g.fillRect(0, 0, 192, 40)
  g.fillStyle = '#9b978c'
  g.beginPath()
  g.arc(96, 20, 7, 0, Math.PI * 2)
  g.fill()
  g.fillStyle = p.colorHex
  g.fillRect(22, 56, 148, 120)
  g.strokeStyle = 'rgba(0,0,0,0.12)'
  g.lineWidth = 2
  g.strokeRect(22, 56, 148, 120)
  g.fillStyle = '#21254b'
  g.font = '700 22px Manrope, sans-serif'
  g.textAlign = 'center'
  const words = name
  g.fillText(words, 96, 214, 170)
  if (current) {
    g.strokeStyle = '#9e210f'
    g.lineWidth = 10
    g.strokeRect(5, 5, 182, 246)
  }
  const t = new THREE.CanvasTexture(c)
  t.colorSpace = THREE.SRGBColorSpace
  t.anisotropy = 4
  return t
}

/** Kurzer Farbname aus dem Produktnamen/der Beschreibung (nur Wörter, die dort vorkommen). */
export function farbname(p: CatalogProduct): string {
  const farben = ['Navy', 'Schwarz', 'Weiß', 'Rot', 'Grau', 'Sand', 'Creme', 'Blau', 'Beige', 'Grün', 'Natur', 'Anthrazit', 'Hellgrau']
  const text = `${p.name} ${p.description}`
  return farben.find((f) => text.includes(f)) ?? p.name.split(' ').slice(-1)[0]!
}

/** Etikettname einer Variante: die Farbe, oder – wenn sich die Varianten nur im Motiv unterscheiden – das Motiv aus der Kennung. */
export function variantenName(p: CatalogProduct, varianten: CatalogProduct[]): string {
  const f = farbname(p)
  if (varianten.filter((v) => farbname(v) === f).length <= 1) return f
  const teil = p.id.split('-').slice(-1)[0]!
  return teil.charAt(0).toUpperCase() + teil.slice(1)
}

interface Props {
  product: CatalogProduct
  variants: CatalogProduct[]
  /** Höhe des Teils (lokale Einheiten) */
  height: number
}

/** Farbvarianten als Stoffetiketten an Fäden in versetzter Höhe rechts neben dem Teil (Video 00-08-47). */
export function VariantLabels({ product, variants, height }: Props) {
  const others = variants
  const group = useRef<THREE.Group>(null)
  const swing = useRef(others.map(() => ({ a: 0, v: 0, appear: 0 })))
  // Die Auswahlkante springt schon beim Klick auf das Ziel, nicht erst nach dem Farbwechsel
  const wipeZiel = useStange((s) => s.wipeZiel)
  const aktivId = wipeZiel ?? product.id
  const mats = useMemo(() => others.map((v) => new THREE.MeshStandardMaterial({ map: labelTexture(v, v.id === aktivId, variantenName(v, others)), roughness: 0.9, side: THREE.DoubleSide })), [others, aktivId])
  useEffect(() => () => mats.forEach((m) => { m.map?.dispose(); m.dispose() }), [mats])
  const thread = useMemo(() => new THREE.MeshBasicMaterial({ color: '#8a8d99' }), [])
  const info = useStange((s) => s.infoSichtbar)
  const { camera, size } = useThree()

  // Abnahme: Bildschirmlage des ersten Etiketts einer anderen Variante
  useEffect(() => {
    window.__etiketten = () => {
      const i = others.findIndex((v) => v.id !== product.id)
      const node = group.current?.children[i]?.children[1]
      if (!node) return null
      const v = new THREE.Vector3()
      node.getWorldPosition(v).project(camera)
      return { x: ((v.x + 1) / 2) * size.width, y: ((1 - v.y) / 2) * size.height }
    }
    return () => {
      window.__etiketten = undefined
    }
  }, [others, product.id, camera, size])

  useEffect(() => {
    const t = token('hoverTurn')
    swing.current.forEach((s, i) => gsap.to(s, { appear: info ? 1 : 0, duration: t.duration, ease: 'back.out(1.6)', delay: info ? i * motion.infoIn.stagger : 0 }))
  }, [info])

  useFrame((_, dt) => {
    const g = group.current
    if (!g) return
    swing.current.forEach((s, i) => {
      s.v += (-s.a * 30 - s.v * 3.2) * Math.min(dt, 0.05)
      s.a += s.v * Math.min(dt, 0.05)
      const child = g.children[i]
      if (child) {
        child.rotation.z = s.a
        child.scale.setScalar(Math.max(0.001, s.appear))
      }
    })
  })

  const onClick = (i: number) => (e: ThreeEvent<MouseEvent>) => {
    e.stopPropagation()
    const s = swing.current[i]!
    s.v += 2.2
    swing.current.forEach((o, j) => j !== i && (o.v += 0.6 / (1 + Math.abs(j - i))))
    const target = others[i]!
    if (target.id !== product.id) railApi.wipeTo(target.id)
  }

  const x0 = 0.4
  const w = 0.1
  const h = 0.13
  return (
    <group ref={group} position={[x0, -0.02, 0.02]}>
      {others.map((v, i) => {
        const len = 0.2 + (i % 3) * 0.13 + Math.floor(i / 3) * 0.05
        const x = (i % 3) * 0.115 + Math.floor(i / 3) * 0.05
        return (
          <group key={v.id} position={[x, 0, 0]}>
            <mesh position={[0, -len / 2, 0]} material={thread}>
              <cylinderGeometry args={[0.0012, 0.0012, len, 4]} />
            </mesh>
            <mesh position={[0, -len - h / 2 + 0.005, 0]} material={mats[i]} onClick={onClick(i)} name={`etikett:${v.id}`}>
              <planeGeometry args={[w, h]} />
            </mesh>
          </group>
        )
      })}
      {/* Höhe des Teils als unsichtbare Referenz für die Szene */}
      <group position-y={-height} />
    </group>
  )
}
