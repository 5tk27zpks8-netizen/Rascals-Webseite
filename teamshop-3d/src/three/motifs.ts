import * as THREE from 'three'
import motive from '../data/motive.json'
import type { Print } from '../data/schema'
import { WIPE_GLSL, type GarmentUniforms } from './garmentMaterial'

const base = import.meta.env.BASE_URL
type Technique = Print['technique']

export function motifSize(id: string): { w: number; h: number } {
  const m = (motive as Record<string, { w: number; h: number }>)[id]
  if (!m) throw new Error(`Motiv ${id} fehlt`)
  return m
}

interface MotifMaps {
  map: THREE.Texture
  normal: THREE.Texture
}

const cache = new Map<string, Promise<MotifMaps>>()

function loadImage(url: string): Promise<HTMLImageElement> {
  return new Promise((resolve, reject) => {
    const img = new Image()
    img.decoding = 'async'
    img.onload = () => resolve(img)
    img.onerror = () => reject(new Error(`Motiv ${url} nicht ladbar`))
    img.src = url
  })
}

/**
 * Erzeugt Farbe + Normalmap je Technik:
 * druck: flach, nur leichte Kante; stick: erhabene Kante + Satinstich-Fäden; patch: Aufnäher mit Rand und Steppnaht.
 */
function build(img: HTMLImageElement, technique: Technique): MotifMaps {
  const pad = technique === 'patch' ? Math.round(Math.max(img.width, img.height) * 0.06) : 4
  const W = img.width + pad * 2
  const H = img.height + pad * 2
  const color = document.createElement('canvas')
  color.width = W
  color.height = H
  const c = color.getContext('2d', { willReadFrequently: true })!
  if (technique === 'patch') {
    // Aufnäher: Motivumriss weich erweitert, heller Twill-Grund, dunkler Rand
    c.filter = `blur(${pad * 0.5}px)`
    c.drawImage(img, pad, pad)
    c.filter = 'none'
    const d = c.getImageData(0, 0, W, H)
    for (let i = 0; i < d.data.length; i += 4) {
      const a = d.data[i + 3]! > 6 ? 255 : 0
      d.data[i] = 236
      d.data[i + 1] = 232
      d.data[i + 2] = 222
      d.data[i + 3] = a
    }
    c.putImageData(d, 0, 0)
  }
  c.drawImage(img, pad, pad)
  const px = c.getImageData(0, 0, W, H)

  // Höhenfeld aus Alpha (weich), bei Stick zusätzlich diagonale Fäden
  const blur = document.createElement('canvas')
  blur.width = W
  blur.height = H
  const b = blur.getContext('2d', { willReadFrequently: true })!
  b.filter = `blur(${technique === 'druck' ? 1 : technique === 'stick' ? 2.5 : 3.5}px)`
  b.drawImage(color, 0, 0)
  const ha = b.getImageData(0, 0, W, H).data
  const h = new Float32Array(W * H)
  const thread = technique === 'stick' ? 0.42 : 0
  for (let y = 0; y < H; y++) {
    for (let x = 0; x < W; x++) {
      const i = y * W + x
      const a = ha[i * 4 + 3]! / 255
      // Satinstich: ca. 0,45 mm breite Fäden schräg, Höhe innen voller als am Rand
      const lines = thread ? Math.sin(((x + y) / 4.6) * Math.PI) * thread * Math.min(1, a * 1.4) : 0
      h[i] = a + lines
    }
  }
  const strength = technique === 'druck' ? 0.6 : technique === 'stick' ? 3.2 : 4.5
  const nimg = c.createImageData(W, H)
  for (let y = 0; y < H; y++) {
    for (let x = 0; x < W; x++) {
      const i = y * W + x
      const l = h[y * W + Math.max(0, x - 1)]!
      const r = h[y * W + Math.min(W - 1, x + 1)]!
      const u = h[Math.max(0, y - 1) * W + x]!
      const d = h[Math.min(H - 1, y + 1) * W + x]!
      const nx = -(r - l) * strength
      const ny = (d - u) * strength
      const len = Math.hypot(nx, ny, 1)
      nimg.data[i * 4] = (nx / len) * 127.5 + 127.5
      nimg.data[i * 4 + 1] = (ny / len) * 127.5 + 127.5
      nimg.data[i * 4 + 2] = (1 / len) * 127.5 + 127.5
      nimg.data[i * 4 + 3] = 255
    }
  }
  const ncan = document.createElement('canvas')
  ncan.width = W
  ncan.height = H
  ncan.getContext('2d')!.putImageData(nimg, 0, 0)
  if (technique === 'stick') {
    // Fäden schattieren sich zum Rand hin selbst ab, Garn ist etwas satter als die Druckvorlage
    for (let i = 0; i < W * H; i++) {
      const a = ha[i * 4 + 3]! / 255
      const f = 0.86 * (0.72 + 0.28 * Math.min(1, Math.max(0, (a - 0.35) / 0.55))) * (1 + (h[i]! - a) * 0.35)
      px.data[i * 4] = Math.min(255, px.data[i * 4]! * f)
      px.data[i * 4 + 1] = Math.min(255, px.data[i * 4 + 1]! * f)
      px.data[i * 4 + 2] = Math.min(255, px.data[i * 4 + 2]! * f)
    }
  }
  c.putImageData(px, 0, 0)
  const map = new THREE.CanvasTexture(color)
  map.colorSpace = THREE.SRGBColorSpace
  map.anisotropy = 8
  const normal = new THREE.CanvasTexture(ncan)
  normal.anisotropy = 8
  return { map, normal }
}

export function loadMotif(id: string, technique: Technique): Promise<MotifMaps> {
  const key = `${id}|${technique}`
  let p = cache.get(key)
  if (!p) {
    p = loadImage(`${base}motive/${id}.webp`).then((img) => build(img, technique))
    cache.set(key, p)
  }
  return p
}

/** Seitenverhältnis inkl. Patch-Rand */
export function motifAspect(id: string, technique: Technique): number {
  const s = motifSize(id)
  const pad = technique === 'patch' ? Math.round(Math.max(s.w, s.h) * 0.06) : 4
  return (s.h + pad * 2) / (s.w + pad * 2)
}

/** Decal-Material: technikabhängiger Glanz, Wipe-Maske (alt oberhalb / neu unterhalb der Kante). */
export function createDecalMaterial(maps: MotifMaps, technique: Technique, uniforms: GarmentUniforms, mode: 'immer' | 'alt' | 'neu'): THREE.MeshPhysicalMaterial {
  const m = new THREE.MeshPhysicalMaterial({
    map: maps.map,
    normalMap: maps.normal,
    normalScale: new THREE.Vector2(1, 1),
    transparent: true,
    alphaTest: 0.04,
    depthWrite: false,
    polygonOffset: true,
    polygonOffsetFactor: -4,
    polygonOffsetUnits: -4,
    roughness: technique === 'druck' ? 0.62 : technique === 'stick' ? 0.48 : 0.82,
    sheen: technique === 'stick' ? 0.9 : 0.2,
    sheenRoughness: 0.4,
    sheenColor: new THREE.Color('#ffffff'),
  })
  const modeValue = mode === 'immer' ? 0 : mode === 'alt' ? 1 : 2
  m.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, uniforms, { uMode: { value: modeValue } })
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vObj;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvObj = position;')
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>\nvarying vec3 vObj;\nuniform float uMode;\n${WIPE_GLSL}`)
      .replace(
        '#include <alphatest_fragment>',
        `float wm = wipeMask(vObj);
if (uMode > 0.5 && uMode < 1.5) diffuseColor.a *= (uWipeActive > 0.5 ? 1.0 - wm : 1.0);
if (uMode > 1.5) diffuseColor.a *= wm;
#include <alphatest_fragment>`,
      )
  }
  m.customProgramCacheKey = () => `decal-${modeValue}`
  return m
}
