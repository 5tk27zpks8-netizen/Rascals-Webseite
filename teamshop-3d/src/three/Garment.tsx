import { useEffect, useMemo, useRef, type ReactNode } from 'react'
import * as THREE from 'three'
import { useGLTF } from '@react-three/drei'
import { DecalGeometry } from 'three/examples/jsm/geometries/DecalGeometry.js'
import bases from '../data/bases.json'
import type { CatalogProduct } from '../data/catalog'
import { createGarmentMaterial, createGarmentUniforms, createMetalMaterial, katalogBereit, type CapShape, type GarmentUniforms, type KatalogTextur, type NahtConfig, type Part } from './garmentMaterial'
import texturen from '../data/texturen.json'
import { createDecalMaterial, loadMotif, motifAspect } from './motifs'

const base = import.meta.env.BASE_URL

export interface BaseInfo {
  base: string
  kind: string
  lods: Record<string, { file: string; tris: number }>
  zones: Record<string, { position: number[]; normal: number[]; side: string; drehung?: number }>
  bbox: { min: number[]; max: number[] }
  cap?: CapShape
  naht?: NahtConfig
  /** nur bei Teilen, die auf dem Körper simuliert wurden (Umrissmasken für die Katalogmotive) */
  projektion?: Record<string, unknown>
}

export const baseInfo = bases as unknown as Record<string, BaseInfo>

export type Lod = 'detail' | 'rack'

export function modelUrl(baseName: string, lod: Lod): string {
  const info = baseInfo[baseName]
  if (!info) throw new Error(`Grundmodell ${baseName} fehlt`)
  const l = info.lods[lod] ?? info.lods.detail!
  return `${base}modelle/${l.file}`
}

export function hasModel(baseName: string): boolean {
  return baseName in baseInfo
}

/** Produkte mit Katalogfoto auf dem Stoff (Farbe, Wäsche und Motive kommen aus dem Bild). */
const KATALOG = texturen as Record<string, KatalogTextur>

const PARTS: Part[] = ['stoff', 'innen', 'unterschirm', 'kordel', 'band']
const metal = createMetalMaterial()
const wood = new THREE.MeshStandardMaterial({ color: '#5b3a22', roughness: 0.42, name: 'holz' })

/** Zonen ohne eigenen Eintrag im Grundmodell weichen auf eine verwandte Zone aus. */
const ZONE_FALLBACK: Record<string, string[]> = {
  'brust-mitte-unten': ['brust-mitte'],
  'ruecken-vertikal-neben': ['ruecken-vertikal', 'ruecken-mitte'],
  'ruecken-vertikal': ['ruecken-mitte'],
  'ruecken-mitte': ['ruecken-oben'],
  nacken: ['ruecken-oben'],
  'front-mitte': ['brust-mitte'],
  'brust-mitte': ['front-mitte'],
}

export function resolveZone(info: BaseInfo, zone: string) {
  if (info.zones[zone]) return info.zones[zone]
  for (const z of ZONE_FALLBACK[zone] ?? []) if (info.zones[z]) return info.zones[z]
  return null
}

interface GarmentProps {
  product: CatalogProduct
  lod?: Lod
  uniforms?: GarmentUniforms
  /** Ziel des Farbwechsels (Modul B); Motive des Ziels erscheinen, wenn die Kante sie erreicht */
  wipeTo?: CatalogProduct | null
  onReady?: () => void
  /** Haken als eigenes Objekt (bleibt beim Drehen stehen) */
  onHook?: (hook: THREE.Object3D | null) => void
  children?: ReactNode
}

const baked = new WeakSet<THREE.Object3D>()

/** meshopt quantisiert Positionen über Knoten-Transformationen. Für Decals, Farbwechsel und Schwingen
 * brauchen wir Geometrie im Raum des Grundmodells: Transformationen einmal in die Geometrie backen. */
function bakeTransforms(root: THREE.Object3D) {
  if (baked.has(root)) return
  baked.add(root)
  root.updateMatrixWorld(true)
  const inv = root.matrixWorld.clone().invert()
  // gleiche Geometrie an mehreren Knoten (z. B. Kordelspitzen): vor dem Backen je Knoten eine eigene Kopie
  const seen = new Set<THREE.BufferGeometry>()
  root.traverse((o) => {
    const mesh = o as THREE.Mesh
    if (!mesh.isMesh) return
    if (seen.has(mesh.geometry)) mesh.geometry = mesh.geometry.clone()
    seen.add(mesh.geometry)
  })
  root.traverse((o) => {
    const mesh = o as THREE.Mesh
    if (!mesh.isMesh) return
    const g = mesh.geometry
    for (const name of ['position', 'normal', 'uv', 'uv1', 'color']) {
      const a = g.getAttribute(name) as THREE.BufferAttribute | undefined
      if (!a || (a.array instanceof Float32Array && !a.normalized)) continue
      const f = new Float32Array(a.count * a.itemSize)
      for (let i = 0; i < a.count; i++) for (let k = 0; k < a.itemSize; k++) f[i * a.itemSize + k] = a.getComponent(i, k)
      g.setAttribute(name, new THREE.BufferAttribute(f, a.itemSize))
    }
    g.applyMatrix4(inv.clone().multiply(mesh.matrixWorld))
    g.computeBoundingBox()
    g.computeBoundingSphere()
  })
  root.traverse((o) => {
    if (o === root) return
    o.position.set(0, 0, 0)
    o.quaternion.identity()
    o.scale.set(1, 1, 1)
    o.updateMatrix()
  })
}

function useGarmentScene(product: CatalogProduct, lod: Lod, uniforms: GarmentUniforms) {
  const gltf = useGLTF(modelUrl(product.base, lod), false, true)
  return useMemo(() => {
    bakeTransforms(gltf.scene)
    const scene = gltf.scene.clone(true)
    const mats = new Map<string, THREE.Material>()
    let stoff: THREE.Mesh | null = null
    scene.traverse((o) => {
      const mesh = o as THREE.Mesh
      if (!mesh.isMesh) return
      mesh.castShadow = true
      mesh.receiveShadow = true
      const g = mesh.geometry
      if (!g.getAttribute('color')) {
        // Teile ohne Vertexfarbe (Kordeln, Metall): AO = 1, keine Rippe/Naht (mit Nahtabständen: B = weit weg)
        const n = g.getAttribute('position').count
        const fern = baseInfo[product.base]?.naht ? 1 : 0
        g.setAttribute('color', new THREE.BufferAttribute(new Float32Array(n * 4).fill(1).map((v, i) => (i % 4 === 1 ? 0 : i % 4 === 2 ? fern : v)), 4))
      }
      const first = Array.isArray(mesh.material) ? mesh.material[0] : mesh.material
      const isStoff = first?.name.replace(/\.\d+$/, '') === 'stoff'
      if (isStoff && (!stoff || g.getAttribute('position').count > (stoff as THREE.Mesh).geometry.getAttribute('position').count)) stoff = mesh
      const assign = (mat: THREE.Material) => {
        const name = mat.name.replace(/\.\d+$/, '') as Part | 'metall' | 'holz'
        if (name === 'metall') return metal
        if (name === 'holz') return wood
        const part: Part = PARTS.includes(name as Part) ? (name as Part) : 'stoff'
        let m = mats.get(part)
        if (!m) {
          m = createGarmentMaterial({ color: product.colorHex, fabric: product.fabric, part: part === 'kordel' ? 'stoff' : part, uniforms, cap: baseInfo[product.base]?.cap, naht: baseInfo[product.base]?.naht, katalog: KATALOG[product.id] })
          mats.set(part, m)
        }
        return m
      }
      mesh.material = Array.isArray(mesh.material) ? mesh.material.map(assign) : assign(mesh.material)
    })
    // Haken getrennt halten: er dreht im Detail nicht mit
    let hook: THREE.Object3D | null = null
    scene.traverse((o) => {
      if (!hook && o.name.startsWith('haken')) hook = o
    })
    if (hook) (hook as THREE.Object3D).removeFromParent()
    scene.traverse((o) => {
      const mesh = o as THREE.Mesh
      if (mesh.isMesh && o.name.startsWith('buegel')) mesh.material = wood
      // Innenblende (Mittelebene): bei Teilen vom Körper (mit Umrissprojektion) überflüssig, das Innenfutter
      // verdeckt den Durchblick. Sie schimmerte dort hauchdünn als Linie durch die Frontmitte.
      if (mesh.isMesh && o.name.startsWith('blende') && baseInfo[product.base]?.projektion) mesh.visible = false
    })
    return { scene, stoff: stoff as THREE.Mesh | null, mats, hook: hook as THREE.Object3D | null }
  }, [gltf, product.id, product.base, product.colorHex, product.fabric, uniforms])
}

function addDecals(target: THREE.Mesh, root: THREE.Object3D, product: CatalogProduct, uniforms: GarmentUniforms, mode: 'immer' | 'alt' | 'neu', alive: () => boolean): Promise<THREE.Mesh[]> {
  const info = baseInfo[product.base]!
  // Motive stecken schon im Katalogfoto, bis auf die, die sich dort nicht vom Stoff trennen lassen
  const kat = mode !== 'neu' ? KATALOG[product.id] : undefined
  const prints = kat ? product.prints.filter((p) => kat.decals?.includes(p.motif)) : product.prints
  const saved = target.matrixWorld.clone()
  const bereit = kat ? katalogBereit(kat) : Promise.resolve()
  return Promise.all(
    prints.map(async (print) => {
      await bereit
      const zone = resolveZone(info, print.zone)
      if (!zone) return null
      const maps = await loadMotif(print.motif, print.technique)
      if (!alive()) return null
      const w = print.widthCm / 100
      const h = w * motifAspect(print.motif, print.technique)
      const pos = new THREE.Vector3(...(zone.position as [number, number, number]))
      const n = new THREE.Vector3(...(zone.normal as [number, number, number])).normalize()
      // Oberteile: waagerecht projizieren (Motiv steht aufrecht). Cap: entlang der geneigten Kronenfront,
      // sonst wird das Motiv in die Länge gezogen und läuft seitlich über die Rundung.
      const helper = new THREE.Object3D()
      helper.position.copy(pos)
      helper.lookAt(pos.clone().add(info.kind === 'cap' ? n.clone() : new THREE.Vector3(n.x, 0, n.z).normalize()))
      // senkrechte Schriftzüge: in der Stoffebene gedreht
      if (zone.drehung) helper.rotateZ((zone.drehung * Math.PI) / 180)
      const depth = Math.min(0.085, Math.max(0.03, w * 0.6))
      target.matrixWorld.identity()
      const geo = new DecalGeometry(target, pos, helper.rotation, new THREE.Vector3(w, h, depth))
      target.matrixWorld.copy(saved)
      // Motiv 0,4 mm (Stick/Patch 0,8 mm) über den Stoff heben statt großem Tiefenversatz
      const lift = print.technique === 'druck' ? 0.0004 : print.technique === 'stick' ? 0.0005 : 0.0008
      const pa = geo.getAttribute('position') as THREE.BufferAttribute
      const na = geo.getAttribute('normal') as THREE.BufferAttribute
      for (let i = 0; i < pa.count; i++) pa.setXYZ(i, pa.getX(i) + na.getX(i) * lift, pa.getY(i) + na.getY(i) * lift, pa.getZ(i) + na.getZ(i) * lift)
      pa.needsUpdate = true
      const mesh = new THREE.Mesh(geo, createDecalMaterial(maps, print.technique, uniforms, mode, product.fabric.startsWith('washed')))
      mesh.name = `motiv:${print.motif}`
      mesh.renderOrder = 2
      root.add(mesh)
      return mesh
    }),
  )
    .then((l) => bereit.then(() => l))
    .then((l) => l.filter((m): m is THREE.Mesh<DecalGeometry, THREE.MeshPhysicalMaterial> => m !== null))
}

export function Garment({ product, lod = 'detail', uniforms: given, wipeTo = null, onReady, onHook, children }: GarmentProps) {
  const uniforms = useMemo(() => given ?? createGarmentUniforms(), [given])
  const { scene, stoff, mats, hook } = useGarmentScene(product, lod, uniforms)
  useEffect(() => {
    onHook?.(hook)
  }, [hook, onHook])
  const readyRef = useRef(onReady)
  readyRef.current = onReady

  useEffect(() => {
    const info = baseInfo[product.base]
    if (info) uniforms.uWipeRange.value.set(info.bbox.min[1]!, info.bbox.max[1]!)
  }, [product.base, uniforms])

  useEffect(() => {
    if (!stoff) return
    let alive = true
    const added: THREE.Mesh[] = []
    const jobs = [addDecals(stoff, scene, product, uniforms, wipeTo ? 'alt' : 'immer', () => alive)]
    if (wipeTo) {
      uniforms.uWipeColor.value.set(wipeTo.colorHex)
      jobs.push(addDecals(stoff, scene, wipeTo, uniforms, 'neu', () => alive))
    }
    Promise.all(jobs).then((lists) => {
      for (const l of lists) added.push(...l)
      if (alive) requestAnimationFrame(() => readyRef.current?.())
    })
    return () => {
      alive = false
      for (const m of added) {
        m.removeFromParent()
        m.geometry.dispose()
        ;(m.material as THREE.Material).dispose()
      }
    }
  }, [stoff, scene, product, wipeTo, uniforms])

  useEffect(() => () => mats.forEach((m) => m.dispose()), [mats])

  return (
    <group>
      <primitive object={scene} />
      {children}
    </group>
  )
}

export function preloadModel(baseName: string, lod: Lod = 'detail') {
  if (hasModel(baseName)) useGLTF.preload(modelUrl(baseName, lod), false, true)
}
