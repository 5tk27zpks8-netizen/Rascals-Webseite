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

/** Garnfarben-Schlüssel: grob quantisierte Farbe, damit jede Stickfarbe eine eigene Stichrichtung bekommt. */
function garnKey(d: Uint8ClampedArray, i: number): number {
  return ((d[i * 4]! >> 6) << 4) | ((d[i * 4 + 1]! >> 6) << 2) | (d[i * 4 + 2]! >> 6)
}

/** Fadenrichtung je Garnfarbe: Rot, Blau/Navy, Weiß und Dunkel laufen sichtbar verschieden. */
function satinWinkel(d: Uint8ClampedArray, i: number): number {
  const r = d[i * 4]! / 255
  const g = d[i * 4 + 1]! / 255
  const b = d[i * 4 + 2]! / 255
  const mx = Math.max(r, g, b)
  const mn = Math.min(r, g, b)
  let grad: number
  if (mx < 0.22) grad = 10
  else if (mx - mn < 0.12 && mx > 0.7) grad = 80
  else if (r >= b && r >= g) grad = 35
  else if (b >= r) grad = -55
  else grad = -20
  return (grad * Math.PI) / 180
}

/**
 * Höhenfeld für Satinstich: Flächen je Garnfarbe mit eigener Fadenrichtung (weiche, glänzende Fäden),
 * der Rand als erhabene Kontur, deren Fäden quer zur Kante laufen; Farbwechsel bekommen eine feine Fuge.
 */
function fadenHash(n: number): number {
  const s = Math.sin(n * 127.1 + 311.7) * 43758.5453
  return s - Math.floor(s)
}

function satin(h: Float32Array, faden: Float32Array, ha: Uint8ClampedArray, hb: Uint8ClampedArray, col: Uint8ClampedArray, W: number, H: number) {
  // feine Stichbreite (rund 1 mm am Modell), Fäden nur leicht abgesetzt
  const period = 7
  for (let y = 0; y < H; y++) {
    for (let x = 0; x < W; x++) {
      const i = y * W + x
      const a = ha[i * 4 + 3]! / 255
      if (a <= 0.01) {
        h[i] = 0
        continue
      }
      const al = ha[(y * W + Math.max(0, x - 2)) * 4 + 3]! - ha[(y * W + Math.min(W - 1, x + 2)) * 4 + 3]!
      const au = ha[(Math.max(0, y - 2) * W + x) * 4 + 3]! - ha[(Math.min(H - 1, y + 2) * W + x) * 4 + 3]!
      const g = Math.hypot(al, au)
      let ridge: number
      let rand = 0
      if (g > 40 && a < 0.97) {
        // Kontur: Fäden quer zur Kante -> Streifen entlang der Kante
        const tx = -au / g
        const ty = al / g
        ridge = Math.sin(((x * tx + y * ty) / (period * 0.6)) * Math.PI)
        rand = 0.6 * Math.sin(Math.min(1, a) * Math.PI)
      } else {
        const k = garnKey(col, i)
        // Randband (weit geglättetes Alpha < 0,9): Satinstich quer zur Kontur wie beim echten Umrandungsstich
        const b0 = hb[i * 4 + 3]! / 255
        const bl = hb[(y * W + Math.max(0, x - 3)) * 4 + 3]! - hb[(y * W + Math.min(W - 1, x + 3)) * 4 + 3]!
        const bu = hb[(Math.max(0, y - 3) * W + x) * 4 + 3]! - hb[(Math.min(H - 1, y + 3) * W + x) * 4 + 3]!
        const bg = Math.hypot(bl, bu)
        let proj: number
        if (b0 < 0.9 && bg > 3) {
          proj = (x * (-bu / bg) + y * (bl / bg)) / (period * 2.2)
          rand = 0.12
        } else {
          const w = satinWinkel(col, i)
          proj = (x * -Math.sin(w) + y * Math.cos(w)) / period
        }
        // jeder Faden etwas anders hoch: wirkt wie einzelne Fäden statt Raster
        const jit = (fadenHash(Math.floor(proj) + k * 13.0) - 0.5) * 0.5
        ridge = Math.sin(proj * Math.PI) * (1 + jit) + jit * 0.4
        const kr = garnKey(col, y * W + Math.min(W - 1, x + 2))
        const kd = garnKey(col, Math.min(H - 1, y + 2) * W + x)
        if (kr !== k || kd !== k) rand = -0.45
      }
      // weich gerundete Fäden statt harter Punkte
      const soft = Math.min(1, Math.max(0, 0.5 + 0.5 * ridge))
      h[i] = a * (1 + rand) + 0.32 * (soft * soft - 0.5) * Math.min(1, a * 1.4)
      // Fadenschattierung für die Farbe; Randband (rand > 0) deutlicher, weil weißes Garn sonst glatt wirkt
      faden[i] = rand > 0 ? 0.76 + 0.24 * soft : 0.9 + 0.1 * soft
    }
  }
}

/** Patch-Maße im Bild (8 cm Patchbreite): Overlock-Rand 3,5 mm, Stich 1,2 mm, Webfaden 0,3 mm,
 * Schattenfuge zwischen Rand und Grund 0,45 mm, Außenkante auf 0,5 mm gerundet. */
function patchMasse(W: number) {
  const mm = W / 80
  return { rand: 3.5 * mm, stich: 1.2 * mm, faden: 0.3 * mm, fuge: 0.45 * mm, kante: 0.5 * mm, mm }
}

/** Overlock-Rand: Abstand zur Kante (0 = außen) und Schrägstich-Muster (0..1) je Pixel. */
function overlock(x: number, y: number, W: number, H: number) {
  const { rand, stich } = patchMasse(W)
  const e = Math.min(x, y, W - 1 - x, H - 1 - y)
  if (e >= rand) return { e, ring: 0, s: 0 }
  // Längskoordinate entlang der jeweils nächsten Kante, Fäden schräg über den Rand gelegt
  const laengs = e === y || e === H - 1 - y ? x : y
  const ph = (laengs + e * 0.7) / stich
  const s = 0.5 + 0.5 * Math.sin(ph * Math.PI * 2)
  const ring = Math.sin((e / rand) * Math.PI)
  return { e, ring, s }
}

/** Patch-Grund: mattes, fast schwarzes Gewebe, ringsum ein erhabener Overlock-Rand mit Schrägstich. */
function patchGrund(c: CanvasRenderingContext2D, W: number, H: number) {
  const d = c.createImageData(W, H)
  const { faden } = patchMasse(W)
  for (let y = 0; y < H; y++) {
    for (let x = 0; x < W; x++) {
      const i = (y * W + x) * 4
      const o = overlock(x, y, W, H)
      let v: number
      // Werte gegen den Katalog gemessen: der matte Grund rendert unter dem Studiolicht rund (20, 20, 22)
      if (o.ring > 0) v = 30 + 30 * o.s * o.ring
      else {
        // Leinwandbindung: Kett- und Schussfäden abwechselnd oben
        const kx = Math.floor(x / faden)
        const ky = Math.floor(y / faden)
        v = (kx + ky) % 2 ? 31 : 36
      }
      d.data[i] = v
      d.data[i + 1] = v
      d.data[i + 2] = v + 1
      d.data[i + 3] = 255
    }
  }
  c.putImageData(d, 0, 0)
}

/**
 * Höhenfeld und Feinschattierung des Patches: Leinwandbindung im Grund (Fäden 0,3 mm), Overlock-Rand als Wulst
 * mit eigener Schattenfuge zum Grund, Außenkante gerundet; das Motiv ist eingewebt (feine Schrägbindung, leicht erhaben).
 */
function patchHoehe(h: Float32Array, motivAlpha: Uint8ClampedArray, farbe: Uint8ClampedArray, W: number, H: number) {
  const { faden, fuge, kante, rand, mm } = patchMasse(W)
  for (let y = 0; y < H; y++) {
    for (let x = 0; x < W; x++) {
      const i = y * W + x
      const o = overlock(x, y, W, H)
      const a = motivAlpha[i * 4 + 3]! / 255
      // Leinwandbindung: Kett- und Schussfäden wechselnd oben, je Faden ein runder Buckel
      const kx = Math.floor(x / faden)
      const ky = Math.floor(y / faden)
      const fx = Math.sin(((x % faden) / faden) * Math.PI)
      const fy = Math.sin(((y % faden) / faden) * Math.PI)
      const web = 0.11 * ((kx + ky) % 2 ? fx : fy) * (1 - a)
      // eingewebtes Motiv: Schrägbindung, Fäden rund 0,5 mm
      const koeper = 0.5 + 0.5 * Math.sin(((x * 0.8 + y) / (0.5 * mm)) * Math.PI)
      const rund = Math.sin(Math.min(1, o.e / kante) * Math.PI * 0.5)
      const schatten = Math.exp(-(((o.e - rand) / fuge) ** 2))
      h[i] = rund * (0.6 + web + o.ring * (0.55 + 0.14 * o.s) - 0.35 * schatten + a * (0.5 + 0.14 * koeper))
      // erhabene Schrift wirft nach unten einen schmalen Schatten auf den Grund (Licht von oben)
      const oben = y >= 4 ? motivAlpha[(i - 4 * W) * 4 + 3]! / 255 : 0
      const wurf = a < 0.3 ? 0.4 * oben : 0
      // Farbe: Fuge und gerundete Kante im Schatten, Garn im Motiv leicht unruhig
      const k = (1 - 0.55 * schatten) * (0.55 + 0.45 * rund) * (1 - wurf) * (a > 0.3 ? 0.84 + 0.16 * koeper : 1)
      farbe[i * 4] = farbe[i * 4]! * k
      farbe[i * 4 + 1] = farbe[i * 4 + 1]! * k
      farbe[i * 4 + 2] = farbe[i * 4 + 2]! * k
    }
  }
}

/**
 * Erzeugt Farbe + Normalmap je Technik:
 * druck: flach, nur leichte Kante; stick: erhabene Kante + Satinstich-Fäden; patch: Aufnäher mit Rand und Steppnaht.
 */
function build(img: HTMLImageElement, technique: Technique): MotifMaps {
  const pad = motifPad(img.width, img.height, technique)
  const W = img.width + pad * 2
  const H = img.height + pad * 2
  const color = document.createElement('canvas')
  color.width = W
  color.height = H
  const c = color.getContext('2d', { willReadFrequently: true })!
  if (technique === 'patch') {
    // Aufnäher wie im Katalog (Beanies, Folie 41/42): rechteckiger, dunkler Webgrund mit umkettetem Rand
    // und umlaufender Steppnaht; das Motiv liegt darauf
    patchGrund(c, W, H)
  }
  if (technique === 'stick') {
    // erhabene Stickerei wirft einen schmalen, weichen Schatten auf den Stoff
    c.save()
    c.shadowColor = 'rgba(0, 0, 0, 0.7)'
    c.shadowBlur = pad * 0.6
    c.shadowOffsetY = pad * 0.3
    c.drawImage(img, pad, pad)
    c.restore()
  }
  c.drawImage(img, pad, pad)
  const px = c.getImageData(0, 0, W, H)

  // Höhenfeld aus Alpha (weich), bei Stick zusätzlich diagonale Fäden
  const blur = document.createElement('canvas')
  blur.width = W
  blur.height = H
  const b = blur.getContext('2d', { willReadFrequently: true })!
  b.filter = `blur(${technique === 'druck' ? 1 : technique === 'stick' ? 2.5 : 3.5}px)`
  // Höhe nur aus dem Motiv selbst (der Stick-Schatten liegt flach auf dem Stoff)
  if (technique === 'stick') b.drawImage(img, pad, pad)
  else b.drawImage(color, 0, 0)
  const ha = b.getImageData(0, 0, W, H).data
  const h = new Float32Array(W * H)
  const faden = new Float32Array(W * H).fill(1)
  if (technique === 'stick') {
    // weit geglättetes Alpha: Abstand zur Außenkante für das Randband
    const wide = document.createElement('canvas')
    wide.width = W
    wide.height = H
    const wc = wide.getContext('2d', { willReadFrequently: true })!
    wc.filter = `blur(${Math.max(6, Math.round(Math.max(W, H) * 0.026))}px)`
    wc.drawImage(img, pad, pad)
    satin(h, faden, ha, wc.getImageData(0, 0, W, H).data, px.data, W, H)
  }
  else for (let i = 0; i < W * H; i++) h[i] = ha[i * 4 + 3]! / 255
  if (technique === 'patch') {
    const mo = document.createElement('canvas')
    mo.width = W
    mo.height = H
    const mc = mo.getContext('2d', { willReadFrequently: true })!
    mc.filter = 'blur(1.5px)'
    mc.drawImage(img, pad, pad)
    patchHoehe(h, mc.getImageData(0, 0, W, H).data, px.data, W, H)
  }
  const strength = technique === 'druck' ? 0.6 : technique === 'stick' ? 2.8 : 4.5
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
      const f = 0.72 * (0.78 + 0.22 * Math.min(1, Math.max(0, (a - 0.35) / 0.55))) * (1 + (h[i]! - a) * 0.3) * faden[i]!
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

function motifPad(w: number, h: number, technique: Technique): number {
  if (technique === 'patch') return Math.round(Math.max(w, h) * 0.045)
  if (technique === 'stick') return Math.round(Math.max(w, h) * 0.014) + 4
  return 4
}

/** Seitenverhältnis inkl. Rand (Patch-Grund, Stick-Schatten) */
export function motifAspect(id: string, technique: Technique): number {
  const s = motifSize(id)
  const pad = motifPad(s.w, s.h, technique)
  return (s.h + pad * 2) / (s.w + pad * 2)
}

/** Decal-Material: technikabhängiger Glanz, Wipe-Maske (alt oberhalb / neu unterhalb der Kante). */
export function createDecalMaterial(maps: MotifMaps, technique: Technique, uniforms: GarmentUniforms, mode: 'immer' | 'alt' | 'neu', washed = false): THREE.MeshPhysicalMaterial {
  const m = new THREE.MeshPhysicalMaterial({
    map: maps.map,
    normalMap: maps.normal,
    normalScale: new THREE.Vector2(1, 1),
    transparent: true,
    // Stick: weiche Randpixel anderer Garnfarben (Farbsäume an Spitzen) abschneiden
    alphaTest: technique === 'stick' ? 0.22 : 0.04,
    depthWrite: false,
    polygonOffset: true,
    // kleiner Versatz: die Geometrie liegt schon 0,4 mm über dem Stoff; großer Faktor ließe das
    // Motiv bei streifendem Blick durch die Kontur scheinen
    polygonOffsetFactor: -1,
    polygonOffsetUnits: -2,
    roughness: technique === 'druck' ? 0.62 : technique === 'stick' ? 0.38 : 0.92,
    // Garnglanz nur leicht: zu viel Schimmer hellt Rot zu Rosa auf; Patch-Gewebe matt
    sheen: technique === 'patch' ? 0 : 0.2,
    specularIntensity: technique === 'patch' ? 0.5 : 1,
    sheenRoughness: 0.4,
    sheenColor: new THREE.Color('#ffffff'),
  })
  const modeValue = mode === 'immer' ? 0 : mode === 'alt' ? 1 : 2
  m.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, uniforms, { uMode: { value: modeValue }, uFade: { value: washed && technique === 'druck' ? 1 : 0 } })
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vObj;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvObj = position;')
    shader.fragmentShader = shader.fragmentShader
      .replace(
        '#include <common>',
        `#include <common>
varying vec3 vObj;
uniform float uMode;
uniform float uFade;
${WIPE_GLSL}
float dHash(vec3 p) { return fract(sin(dot(p, vec3(127.1, 311.7, 74.7))) * 43758.5453); }
float dNoise(vec3 x) {
  vec3 i = floor(x); vec3 f = fract(x); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(mix(dHash(i), dHash(i + vec3(1, 0, 0)), f.x), mix(dHash(i + vec3(0, 1, 0)), dHash(i + vec3(1, 1, 0)), f.x), f.y),
             mix(mix(dHash(i + vec3(0, 0, 1)), dHash(i + vec3(1, 0, 1)), f.x), mix(dHash(i + vec3(0, 1, 1)), dHash(i + vec3(1, 1, 1)), f.x), f.y), f.z);
}`,
      )
      .replace(
        '#include <map_fragment>',
        `#include <map_fragment>
// Druck auf gewaschenem Stoff: mitgewaschen, leicht grau und fleckig (Vintage)
if (uFade > 0.5) {
  float fn = dNoise(vObj * 170.0) * 0.6 + dNoise(vObj * 420.0) * 0.4;
  float fc = dNoise(vObj * 28.0);
  diffuseColor.rgb *= 0.86 - 0.05 * smoothstep(0.4, 0.9, fn) - 0.025 * fc;
  // Farbe teils ausgewaschen: der Stoff scheint fleckig durch
  diffuseColor.a *= 1.0 - 0.11 * smoothstep(0.5, 0.95, fn) - 0.04 * smoothstep(0.55, 0.9, fc);
}`,
      )
      .replace(
        '#include <alphatest_fragment>',
        `float wm = wipeMask(vObj);
if (uMode > 0.5 && uMode < 1.5) diffuseColor.a *= (uWipeActive > 0.5 ? 1.0 - wm : 1.0);
if (uMode > 1.5) diffuseColor.a *= wm;
#include <alphatest_fragment>`,
      )
  }
  m.customProgramCacheKey = () => `decal-${modeValue}-${washed ? 'w' : 'n'}`
  return m
}
