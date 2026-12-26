import * as THREE from 'three'
import stoffe from '../data/stoffe.json'

export type FabricName = keyof typeof stoffe

interface FabricMeta {
  tile: number
  roughness: number
  sheen: number
  /** optional je Stoff (fehlt = bisheriges Verhalten aller übrigen Stoffe): */
  /** Helligkeit der Grundfarbe unter dem Studiolicht (Standard 0,86, gewaschen 1) */
  ton?: number
  /** Samtschimmer zum Weiß hin aufgehellt (Standard 0,15); kleiner = Schimmer in der Stofffarbe */
  sheenTon?: number
  /** Garnmelange: Helligkeit je Faden um ± diesen Anteil (Standard 0) */
  meliert?: number
  /** Fugen (Rippentäler): Licht dort aus der Vertex-Verdeckung abdunkeln, 0..1 (Standard 0) */
  fuge?: number
  /** Stärke der Glanzspiegelung (Standard 1) */
  spiegel?: number
  /** Mindestrauheit (Standard 0,84 bei rauen Stoffen) */
  rauMin?: number
  /** Glanz an streifenden Flanken dämpfen, 0..1 (Standard 0): kein lackierter Rand */
  kanteMatt?: number
  /** Maschenbild auch in der Helligkeit (Verdeckung zwischen den Maschen aus der ORM-Karte), 0..1 (Standard 0) */
  masche?: number
  /** Faktor auf die Stärke der Stoff-Normalmap (Standard 1) */
  relief?: number
}

const loader = new THREE.TextureLoader()
const cache = new Map<string, THREE.Texture>()

/** Klone warten auf das Bild des Originals und werden erst dann hochgeladen. */
const pendingClones = new Map<string, THREE.Texture[]>()

function tex(url: string, srgb = false): THREE.Texture {
  let t = cache.get(url)
  if (!t) {
    t = loader.load(url, () => {
      for (const c of pendingClones.get(url) ?? []) c.needsUpdate = true
      pendingClones.delete(url)
    })
    t.wrapS = t.wrapT = THREE.RepeatWrapping
    t.anisotropy = 8
    t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace
    cache.set(url, t)
  }
  return t
}

/** Eigene Kachelung je Material, gleiche Bilddaten. */
function texClone(url: string): THREE.Texture {
  const src = tex(url)
  // nicht clone(): das markiert sofort zum Hochladen, auch solange das Bild noch lädt
  const c = new THREE.Texture()
  c.source = src.source
  c.wrapS = src.wrapS
  c.wrapT = src.wrapT
  c.anisotropy = src.anisotropy
  c.colorSpace = src.colorSpace
  if (src.image) c.needsUpdate = true
  else pendingClones.set(url, [...(pendingClones.get(url) ?? []), c])
  return c
}

const base = import.meta.env.BASE_URL

/** Katalogtextur eines Produkts: Foto von vorn/hinten, auf den Modellumriss gelegt (katalog_textur.py). */
export interface KatalogTextur {
  vorne: string
  hinten?: string
  grund: string
  rahmen: { x0: number; x1: number; z0: number; z1: number }
  /** Motive, die sich im Foto nicht vom Stoff trennen lassen (Flächen in Stofffarbe): als Decal aus der Motivdatei */
  decals?: string[]
}

const katalogCache = new Map<string, { t: THREE.Texture; ready: Promise<void> }>()

function katalogTex(pfad: string) {
  const url = `${base}${pfad}`
  let e = katalogCache.get(url)
  if (!e) {
    let done: () => void = () => {}
    const ready = new Promise<void>((res) => (done = res))
    const t = loader.load(url, () => done(), undefined, () => done())
    t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping
    t.anisotropy = 8
    t.colorSpace = THREE.SRGBColorSpace
    e = { t, ready }
    katalogCache.set(url, e)
  }
  return e
}

/** Wartet, bis die Katalogbilder eines Produkts geladen sind (für Screenshots und Einblendungen). */
export function katalogBereit(k: KatalogTextur | undefined): Promise<void> {
  if (!k) return Promise.resolve()
  return Promise.all([katalogTex(k.vorne).ready, k.hinten ? katalogTex(k.hinten).ready : Promise.resolve()]).then(() => {})
}

export function fabricMeta(name: string): FabricMeta {
  const m = (stoffe as unknown as Record<string, FabricMeta>)[name]
  if (!m) throw new Error(`Stoff ${name} fehlt in stoffe.json`)
  return m
}

/** Stärke der groben Baumwollstruktur (Korn und Relief), die auch auf Shop-Größe sichtbar bleibt. */
const MACRO: Record<string, number> = { sweat: 1, jersey: 0.6, fleece: 1.2, frottee: 1.2, strick: 0.8, twill: 0.7 }

/** UV-Einheit im GLB = 10 cm. */
const UV_UNIT = 0.1

/** Gemeinsame Uniforms für Farbwechsel (Modul B) und Stoffschwingen. */
export interface GarmentUniforms {
  uTime: { value: number }
  uSway: { value: number }
  uWipe: { value: number }
  uWipeColor: { value: THREE.Color }
  uWipeRange: { value: THREE.Vector2 }
  uWipeActive: { value: number }
  /** Umgebungslicht 0..1: 1 = normal; Silhouetten auf der Bühne (Modul E) behalten nur das Kantenlicht */
  uHell: { value: number }
}

export function createGarmentUniforms(): GarmentUniforms {
  return {
    uTime: { value: 0 },
    uSway: { value: 0 },
    uWipe: { value: 0 },
    uWipeColor: { value: new THREE.Color() },
    uWipeRange: { value: new THREE.Vector2(-0.8, 0.2) },
    uWipeActive: { value: 0 },
    uHell: { value: 1 },
  }
}

/** GLSL: Kante des Farbwechsels mit Welle und "Fingern" (von unten nach oben). */
export const WIPE_GLSL = /* glsl */ `
uniform float uWipe;
uniform vec2 uWipeRange;
uniform float uWipeActive;
uniform float uTime;
uniform float uHell;
float wipeEdge(vec3 p) {
  // beginnt direkt am Saum, damit der Anfang des Farbwechsels sofort sichtbar ist
  float h = mix(uWipeRange.x - 0.01, uWipeRange.y + 0.08, uWipe);
  float wave = 0.012 * sin(p.x * 31.0 + uTime * 3.1) + 0.007 * sin(p.x * 67.0 - uTime * 2.3);
  // unregelmäßige Finger: Phase und Höhe wandern über den Umfang, kein gleichmäßiger Bogen
  float ph = p.x * 23.0 + 1.3 + 1.7 * sin(p.x * 7.3 + p.z * 11.0) + 0.9 * sin(p.z * 17.0 - p.x * 4.1);
  float amp = 0.5 + 0.5 * sin(p.x * 5.3 + p.z * 9.7 + 0.6);
  float fingers = 0.05 * amp * pow(max(0.0, sin(ph)), 6.0) * (1.0 - abs(uWipe * 2.0 - 1.0));
  return h + wave + fingers;
}
// 1 = schon umgefärbt (unterhalb der Kante), weiche, flüssige Kante
float wipeMask(vec3 p) {
  if (uWipeActive < 0.5) return 0.0;
  return 1.0 - smoothstep(-0.004, 0.004, p.y - wipeEdge(p));
}
// schmaler heller Saum an der laufenden Kante (nasser Farbrand)
float wipeSeam(vec3 p) {
  if (uWipeActive < 0.5) return 0.0;
  return (1.0 - smoothstep(0.0, 0.008, abs(p.y - wipeEdge(p)))) * (1.0 - step(0.999, uWipe));
}
`

export type Part = 'stoff' | 'innen' | 'unterschirm' | 'kordel' | 'band'

/** Maße der Cap-Krone (aus bases.json) für exakte Paneelnähte und Ösen im Shader. */
export interface CapShape {
  rx: number
  ry: number
  h: number
  front: number
  pw: number
  bend?: number
  cut_back?: number
}

/** Steppnähte je Grundschnitt (Abstände in m, <= 0 = keine). saum/tasche: [o1, o2, Raster, Anzahl]. */
export interface NahtConfig {
  stepp: number[]
  saum: number[]
  tasche: number[]
  /** Stiche je Meter·2π (Standard 1150 ≈ 5,5 mm je Stich); kleine Teile feiner */
  stich?: number
}

export interface GarmentMaterialOptions {
  color: string
  fabric: string
  part: Part
  uniforms: GarmentUniforms
  cap?: CapShape
  naht?: NahtConfig
  /** Stoff zeigt das Katalogfoto (Farbe, Wäsche, Motive) statt Grundfarbe und Decals */
  katalog?: KatalogTextur
}

/** Abstände im GLB sind durch diese Länge geteilt (siehe build_base.py NAHT_SKALA). */
const NAHT_SKALA = 0.06

const smooth = (a: number, b: number, x: number) => {
  const t = Math.min(Math.max((x - a) / (b - a), 0), 1)
  return t * t * (3 - 2 * t)
}

/** Ösen auf den Seitenpaneelen (glTF-Koordinaten: y oben, z vorne). */
function capEyelets(c: CapShape): THREE.Vector3[] {
  return [30, 90, 270, 330].map((deg) => {
    const a = (deg * Math.PI) / 180
    const x = Math.sin(a) * c.rx * 0.62
    const yb = -Math.cos(a) * c.ry * 0.62
    const hz = c.h + c.front * smooth(0.05, -0.08, yb)
    const y = hz * Math.pow(1 - Math.pow(0.62, c.pw), 1 / c.pw)
    return new THREE.Vector3(x, y, -yb)
  })
}

/** GLSL: Paneelnähte mit doppelter Steppnaht und gestickte Ösen; liefert Höhe (m) und Abdunklung. */
const CAP_GLSL = /* glsl */ `
uniform vec3 uCapR;
uniform float uCapBend;
uniform float uCapCut;
uniform vec3 uEyelet[4];
vec2 capDetail(vec3 p) {
  float rr = (p.x / uCapR.x) * (p.x / uCapR.x) + (p.z / uCapR.y) * (p.z / uCapR.y);
  // Steppnaht 6 mm über der Schirmnaht (Kronenunterkante), exakt aus der Position statt aus Vertexwerten
  float zc = -uCapBend * p.x * p.x * smoothstep(uCapCut, -0.05, -p.z);
  float bd = abs(p.y - (zc + 0.006));
  float bfw = fwidth(bd) + 1e-5;
  float bph = fract(atan(p.x, p.z) * length(p.xz) / 0.0036);
  float bdash = smoothstep(0.1, 0.25, bph) * (1.0 - smoothstep(0.7, 0.85, bph));
  float bline = (1.0 - smoothstep(0.00025, 0.0006 + bfw, bd)) * step(rr, 1.02) * step(0.85, rr);
#ifdef NAHT
  vec2 bottom = vec2(0.0);
#else
  vec2 bottom = vec2(bline * bdash * 0.6, bline * (0.05 + 0.1 * bdash));
#endif
  float fade = 1.0 - smoothstep(0.972, 0.99, rr);
  if (fade <= 0.0) return bottom;
  float ang = atan(p.x, p.z);
  float r = length(p.xz);
  float seg = 3.14159265 / 3.0;
  float da = ang - seg * floor(ang / seg + 0.5);
  float d = abs(da) * r;
  float fw = fwidth(d) + 1e-5;
  float groove = 1.0 - smoothstep(0.0003, 0.0009 + fw, d);
  float along = p.y - r;
  float ph = fract(along / 0.0036);
  float dash = smoothstep(0.1, 0.25, ph) * (1.0 - smoothstep(0.7, 0.85, ph));
  float row = (1.0 - smoothstep(0.00022, 0.00055 + fw, abs(d - 0.0033))) * dash;
  // Naht verschwindet unter dem Knopf
  float top = smoothstep(0.012, 0.02, r);
  float h = (-groove * 1.0 + row * 0.55) * top;
  float dark = (groove * 0.28 + row * 0.1) * top;
  for (int i = 0; i < 4; i++) {
    float e = length(p - uEyelet[i]);
    float fe = fwidth(e) + 1e-5;
    float ring = 1.0 - smoothstep(0.0007, 0.0007 + fe, abs(e - 0.0027));
    float hole = 1.0 - smoothstep(0.0016, 0.0016 + fe, e);
    h += ring * 0.7 - hole * 1.2;
    dark += hole * 0.55 - ring * 0.04;
  }
  return vec2(h, dark) * fade + bottom;
}
// Innenseite: Nahtband über jeder Paneelnaht (12 mm breit, mit zwei Steppnähten), endet am Knopf
vec2 capTape(vec3 p) {
  float ang = atan(p.x, p.z);
  float r = length(p.xz);
  float seg = 3.14159265 / 3.0;
  float da = ang - seg * floor(ang / seg + 0.5);
  float d = abs(da) * r;
  float fw = fwidth(d) + 1e-5;
  float on = (1.0 - smoothstep(0.0058, 0.0058 + fw, d)) * smoothstep(0.008, 0.014, r);
  float st = (1.0 - smoothstep(0.0003, 0.0003 + fw, abs(d - 0.0045))) * on;
  return vec2(on, st);
}
`

/**
 * Stoffmaterial: Physical + Sheen, Stoff-Normalmap (Kachel nach echter Größe), Rauheit/AO aus ORM,
 * Vertexfarbe R = AO, G = Bündchen (Rippen-Normalmap), B = Naht (Rille per Ableitung).
 */
export function createGarmentMaterial(o: GarmentMaterialOptions): THREE.MeshPhysicalMaterial {
  const meta = fabricMeta(o.fabric)
  const repeat = UV_UNIT / meta.tile
  const normal = texClone(`${base}stoffe/${o.fabric}-n.webp`)
  const orm = texClone(`${base}stoffe/${o.fabric}-orm.webp`)
  for (const t of [normal, orm]) t.repeat.set(repeat, repeat)
  const rib = tex(`${base}stoffe/rippe-n.webp`)
  const ribRepeat = UV_UNIT / fabricMeta('_rippe').tile

  const color = new THREE.Color(o.color)
  const shade = (o.part === 'innen' ? (o.cap ? 0.62 : 0.85) : o.part === 'unterschirm' ? 0.82 : 1) * (o.cap ? 0.66 : 1)
  // Schweißband: dunkles Ripsband im Ton der Krone (nicht schwarz)
  if (o.part === 'band') color.set(o.color).multiplyScalar(0.62).lerp(new THREE.Color('#1d1e22'), 0.35)
  // Gemessen gegen den Katalog: unter dem Studiolicht wirken dichte Stoffe (Sweat, Twill) rund 15 % zu hell
  const ton = meta.ton ?? (o.fabric.startsWith('washed') ? 1 : 0.86)
  color.multiplyScalar(shade * ton)

  const m = new THREE.MeshPhysicalMaterial({
    color,
    roughness: 1,
    roughnessMap: orm,
    aoMap: orm,
    aoMapIntensity: 0.6,
    normalMap: normal,
    normalScale: new THREE.Vector2(...(o.part === 'band' ? [0.45, 0.45] : o.fabric === 'twill' || o.fabric === 'sweat' ? [0.45, 0.45] : [0.35, 0.35]) as [number, number]).multiplyScalar(o.part === 'band' ? 1 : (meta.relief ?? 1)),
    sheen: o.part === 'innen' ? 0.15 : meta.sheen,
    sheenRoughness: 0.8,
    sheenColor: new THREE.Color(o.color).lerp(new THREE.Color('#ffffff'), meta.sheenTon ?? 0.15),
    specularIntensity: meta.spiegel ?? 1,
    side: o.part === 'stoff' ? THREE.FrontSide : THREE.DoubleSide,
  })
  m.name = o.part
  const u = o.uniforms
  const washed = o.fabric.startsWith('washed')
  // gewaschener Jersey ist stumpf: kein Samtschimmer
  if (washed) m.sheen = 0.04
  const variation = washed ? 0.05 : 0.1
  const cap = o.part === 'stoff' && o.cap ? o.cap : undefined
  const capInnen = o.part === 'innen' && o.cap ? o.cap : undefined
  const naht = o.naht
  // Katalogfoto nur auf der Außenseite; Innenstoff und Band bekommen seine Grundfarbe
  // Stoff in der gemessenen Katalogfarbe; nur die Außenseite trägt die Motive aus dem Foto
  const kat = o.katalog && o.part === 'stoff' ? o.katalog : undefined
  if (o.katalog && o.part !== 'band') {
    m.color.set(o.katalog.grund).multiplyScalar(shade * ton)
    m.sheenColor = new THREE.Color(o.katalog.grund).lerp(new THREE.Color('#ffffff'), 0.15)
  }

  m.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, u, {
      uRib: { value: rib },
      uRibRepeat: { value: ribRepeat },
      uOrm: { value: orm },
      uOrmRepeat: { value: repeat },
      uVariation: { value: variation },
      uRough: { value: meta.roughness },
      uCapR: { value: new THREE.Vector3((cap ?? capInnen)?.rx ?? 1, (cap ?? capInnen)?.ry ?? 1, (cap ?? capInnen)?.h ?? 1) },
      uCapBend: { value: (cap ?? capInnen)?.bend ?? 0 },
      uCapCut: { value: (cap ?? capInnen)?.cut_back ?? 0.03 },
      uEyelet: { value: cap ? capEyelets(cap) : [0, 1, 2, 3].map(() => new THREE.Vector3(99, 99, 99)) },
      uStich: { value: naht?.stich ?? 1150 },
      uFine: { value: new THREE.Vector2(...(washed ? [0.0025, 0.008] : [0.03, 0.12]) as [number, number]) },
      uMacro: { value: MACRO[o.fabric] ?? 0 },
      uMeliert: { value: meta.meliert ?? 0 },
      uFuge: { value: meta.fuge ?? 0 },
      uMasche: { value: meta.masche ?? 0 },
      uRauMin: { value: meta.rauMin ?? (meta.roughness > 0.8 ? 0.84 : 0.3) },
      uKanteMatt: { value: meta.kanteMatt ?? 0 },
    })
    if (cap) shader.defines = { ...shader.defines, CAP_DETAIL: '' }
    if (capInnen) shader.defines = { ...shader.defines, CAP_INNEN: '' }
    if (naht) {
      shader.defines = { ...shader.defines, NAHT: '' }
      const v4 = (a: number[]) => new THREE.Vector4(a[0] ?? -1, a[1] ?? -1, a[2] ?? 0, a[3] ?? 0)
      Object.assign(shader.uniforms, {
        uStepp: { value: new THREE.Vector2(naht.stepp[0] ?? -1, naht.stepp[1] ?? -1) },
        uSaum: { value: v4(naht.saum) },
        uTasche: { value: v4(naht.tasche) },
      })
    }
    if (washed) shader.defines = { ...shader.defines, WASHED: '' }
    if (kat) {
      shader.defines = { ...shader.defines, KATALOG: '', ...(kat.hinten ? { KATALOG_HINTEN: '' } : {}) }
      const r = kat.rahmen
      Object.assign(shader.uniforms, {
        uKatV: { value: katalogTex(kat.vorne).t },
        uKatH: { value: katalogTex(kat.hinten ?? kat.vorne).t },
        uKatR: { value: new THREE.Vector4(r.x0, r.x1, r.z0, r.z1) },
      })
    }
    shader.vertexShader = shader.vertexShader
      .replace(
        '#include <common>',
        `#include <common>
uniform float uSway;
uniform float uTime;
attribute vec4 color;
#if defined(NAHT) && !defined(USE_UV1)
attribute vec2 uv1;
#endif
varying vec4 vMask;
varying vec2 vNaht;
varying vec2 vUv0;
varying vec3 vObj;
varying vec3 vObjN;`,
      )
      .replace(
        '#include <begin_vertex>',
        `#include <begin_vertex>
vMask = color;
#ifdef NAHT
// glTF speichert v gespiegelt (1 - v); Blender-Export kehrt es um
vNaht = vec2(uv1.x, 1.0 - uv1.y);
#else
vNaht = vec2(1.0);
#endif
vUv0 = uv;
// Stoff schwingt: unten mehr als am Bügel
float hang = clamp(-position.y, 0.0, 1.0);
transformed.x += sin(uTime * 2.1 + position.y * 5.0) * uSway * hang * hang * 0.6;
transformed.z += sin(uTime * 1.7 + position.y * 4.0 + position.x * 3.0) * uSway * hang * 0.35;
vObj = position;
vObjN = objectNormal;`,
      )
    shader.fragmentShader = shader.fragmentShader
      .replace(
        '#include <common>',
        `#include <common>
varying vec4 vMask;
varying vec2 vNaht;
varying vec2 vUv0;
varying vec3 vObj;
varying vec3 vObjN;
#ifdef KATALOG
uniform sampler2D uKatV;
uniform sampler2D uKatH;
uniform vec4 uKatR;
// Motive aus dem Katalogfoto (RGB + Alpha), orthografisch von vorn und von hinten projiziert.
// An den Flanken blenden sie aus, statt sich zu Streifen zu ziehen.
vec4 katalogMotiv(vec3 p, vec3 n) {
  float v = (uKatR.z - p.y) / (uKatR.z - uKatR.w);
  vec3 nn = normalize(n);
  float zuwendung = smoothstep(0.3, 0.6, abs(nn.z));
  vec4 c;
  if (nn.z >= 0.0) {
    c = texture2D(uKatV, vec2((p.x - uKatR.x) / (uKatR.y - uKatR.x), 1.0 - v));
  } else {
#ifdef KATALOG_HINTEN
    c = texture2D(uKatH, vec2((uKatR.y - p.x) / (uKatR.y - uKatR.x), 1.0 - v));
#else
    c = vec4(0.0);
#endif
  }
  c.a *= zuwendung;
  return c;
}
#endif
uniform float uStich;
uniform vec2 uFine;
uniform float uMacro;
uniform float uMeliert;
uniform float uFuge;
uniform float uMasche;
uniform float uRauMin;
uniform float uKanteMatt;
#ifdef NAHT
uniform vec2 uStepp;
uniform vec4 uSaum;
uniform vec4 uTasche;
// Faden: 0,65 mm breit, scharf über den linear interpolierten Abstand zur Naht
float nahtLinie(float d, float o) {
  if (o <= 0.0) return 0.0;
  float fw = fwidth(d) + 1e-6;
  return (1.0 - smoothstep(0.00032, 0.00032 + fw * 1.2, abs(d - o))) * (1.0 - smoothstep(0.0006, 0.0016, fw));
}
float nahtReihe(float d, vec4 c) {
  float s = nahtLinie(d, c.x) + nahtLinie(d, c.y);
  if (c.w > 0.5 && c.z > 0.0) {
    float k = floor(d / c.z + 0.5);
    if (k >= 1.0 && k <= c.w) s += nahtLinie(d, k * c.z);
  }
  return clamp(s, 0.0, 1.0);
}
#endif
uniform sampler2D uRib;
uniform float uRibRepeat;
uniform sampler2D uOrm;
uniform float uOrmRepeat;
uniform float uVariation;
uniform float uRough;
uniform vec3 uWipeColor;
${WIPE_GLSL}
${CAP_GLSL}
float hash3(vec3 p) {
  return fract(sin(dot(p, vec3(127.1, 311.7, 74.7))) * 43758.5453);
}
float vnoise(vec3 x) {
  vec3 i = floor(x); vec3 f = fract(x); f = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
  return mix(mix(mix(hash3(i), hash3(i + vec3(1, 0, 0)), f.x), mix(hash3(i + vec3(0, 1, 0)), hash3(i + vec3(1, 1, 0)), f.x), f.y),
             mix(mix(hash3(i + vec3(0, 0, 1)), hash3(i + vec3(1, 0, 1)), f.x), mix(hash3(i + vec3(0, 1, 1)), hash3(i + vec3(1, 1, 1)), f.x), f.y), f.z);
}
vec3 seamNormal(vec3 pos, vec3 n, float h) {
  vec3 sx = dFdx(pos); vec3 sy = dFdy(pos);
  vec3 r1 = cross(sy, n); vec3 r2 = cross(n, sx);
  float det = dot(sx, r1);
  vec2 dh = vec2(dFdx(h), dFdy(h));
  vec3 g = sign(det) * (dh.x * r1 + dh.y * r2);
  return normalize(abs(det) * n - g);
}`,
      )
      .replace(
        '#include <color_fragment>',
        `#include <color_fragment>
#ifdef NAHT
float dG = vMask.b * ${NAHT_SKALA.toFixed(3)};
float dT = vMask.a * ${NAHT_SKALA.toFixed(3)};
float dH = vNaht.x * ${NAHT_SKALA.toFixed(3)};
float dP = vNaht.y * ${NAHT_SKALA.toFixed(3)};
float seamM = exp(-(dG * dG) / (0.0016 * 0.0016));
float stitch = clamp(nahtLinie(dT, uStepp.x) + nahtLinie(dT, uStepp.y) + nahtReihe(dH, uSaum) + nahtReihe(dP, uTasche), 0.0, 1.0);
// Waschkante: scharf an der Saumkante, dazu ein breiteres, schwächer ausgewaschenes Band (Katalog rund 2-3 cm)
float edgeM = exp(-(dH * dH) / (0.0045 * 0.0045)) + 0.4 * exp(-(dH * dH) / (0.018 * 0.018));
#else
float seamM = vMask.b;
float stitch = 1.0 - vMask.a;
float edgeM = 0.0;
#endif
#ifdef CAP_INNEN
// Innen decken die Nahtbänder die Kronennähte ab: keine zweite, versetzte Nahtrille daneben
seamM *= 0.12;
#endif
float wiped = wipeMask(vObj);
diffuseColor.rgb = mix(diffuseColor.rgb, uWipeColor * ${shade.toFixed(3)}, wiped);
diffuseColor.rgb += 0.12 * wipeSeam(vObj);
// feine Kachelstruktur ausblenden, sobald sie nicht mehr aufgelöst wird (sonst Moiré)
float fineK = 1.0 - smoothstep(uFine.x, uFine.y, length(fwidth(vUv0 * uOrmRepeat)));
float var = texture2D(uOrm, vUv0 * uOrmRepeat).b * 2.0 - 1.0;
// Maschenbild (nur Stoffe mit 'masche'): zwischen den Maschen dunkel, auf den Maschenschenkeln hell
// früher ausblenden als die übrige Feinstruktur: kleine Maschen schlagen sonst als Karo/Moiré durch
float maschK = 1.0 - smoothstep(0.025, 0.07, length(fwidth(vUv0 * uOrmRepeat)));
float maschR = smoothstep(0.8, 0.98, texture2D(uOrm, vUv0 * uOrmRepeat).r);
diffuseColor.rgb *= mix(1.0, 0.45 + 0.75 * maschR, uMasche * maschK);
diffuseColor.rgb *= 1.0 + var * uVariation * fineK;
// Baumwollmelange: weiches Korn von wenigen Millimetern, auf Shop-Größe sichtbar
vec3 mq1 = mat3(0.8, 0.36, -0.48, -0.6, 0.48, -0.64, 0.0, 0.8, 0.6) * vObj;
vec3 mq2 = mat3(0.36, -0.8, 0.48, 0.93, 0.31, -0.2, 0.0, 0.52, 0.85) * vObj;
float macroN = vnoise(mq1 * 170.0 + 3.1) * 0.6 + vnoise(mq2 * 60.0 + 7.7) * 0.4;
diffuseColor.rgb *= 1.0 + (macroN - 0.5) * 0.5 * uMacro;
// Garnmelange (nur Stoffe mit 'meliert', z. B. Strick): Fasern und Fäden von 0,5 bis 4 mm heller/dunkler
// feinste Oktave nur, solange sie größer als ein Pixel ist (kein Flimmern)
float melFein = 1.0 - smoothstep(0.0005, 0.0015, length(fwidth(vObj)));
float melN = mix(0.5, vnoise(mq1 * 1500.0 + 1.3), melFein) * 0.5 + vnoise(mq2 * 640.0 + 4.1) * 0.3 + vnoise(mq1 * 260.0 + 7.9) * 0.2;
diffuseColor.rgb *= 1.0 + (melN - 0.5) * 2.4 * uMeliert;
// meliertes Garn: einzelne hellere Fasern als Sprenkel (Heather), nur solange sie aufgelöst werden
float faser = smoothstep(0.6, 0.8, vnoise(mq2 * 1100.0 + 9.1)) * mix(0.35, 1.0, melFein);
diffuseColor.rgb *= 1.0 + 2.2 * uMeliert * faser;
#ifdef WASHED
// Garment-Dye-Wäsche: großflächig weiche Aufhellung, an Nähten, Saum und Kanten stärker ausgebleicht
// ruhiges Anthrazit mit weichen, niedrigen Sprenkeln; Aufhellung vor allem an Nähten, Säumen und Kanten
// feines Korn (4-8 mm) als fbm, dazu großflächige Wolken
float n1 = vnoise(vObj * 6.0);
// gedrehte Achsen, damit das Korn nicht in Quadraten steht
vec3 q1 = mat3(0.8, 0.36, -0.48, -0.6, 0.48, -0.64, 0.0, 0.8, 0.6) * vObj;
vec3 q2 = mat3(0.36, -0.8, 0.48, 0.93, 0.31, -0.2, 0.0, 0.52, 0.85) * vObj;
// K4: Korn halb so groß wie zuvor (Katalog: feine Waschspuren statt Wolken von mehreren Zentimetern)
float grain = vnoise(q1 * 380.0 + 1.7) * 0.45 + vnoise(q2 * 210.0 + 5.3) * 0.35 + vnoise(q1 * 84.0 + 2.9) * 0.2;
float cloud = vnoise(q2 * 5.0 + 4.1) * 0.65 + vnoise(q1 * 12.0 + 8.3) * 0.35 - 0.5;
vec3 vdir = normalize(vViewPosition);
float rim = pow(1.0 - abs(dot(normalize(vNormal), vdir)), 2.0);
// Rippe (Kragen, Bündchen) bleibt im Stoffton; Nähte nur leicht und unregelmäßig aufgehellt
float bleach = 0.006 * smoothstep(0.35, 0.9, n1) + 0.006 * smoothstep(0.55, 0.9, grain) + seamM * 0.06 * smoothstep(0.3, 0.85, n1 + 0.4 * cloud) + edgeM * (0.1 + 0.16 * smoothstep(0.2, 0.75, n1 + 0.3 * grain)) * (1.0 - 0.5 * vMask.g) + stitch * 0.06 + rim * 0.01;
// senkrechte Wolkenstreifen wie bei hängend gefärbter Ware
float streak = vnoise(vObj * vec3(16.0, 1.8, 16.0) + 2.3) * 0.55 + vnoise(vObj * vec3(48.0, 4.0, 48.0) + 6.1) * 0.45 - 0.5;
// Katalog: Helligkeit schwankt im Stoff um rund ±10 Stufen -> kräftige Sprenkel aus dem Korn
float speck = smoothstep(0.2, 0.85, grain);
diffuseColor.rgb = diffuseColor.rgb * (0.72 + 0.45 * speck) * (1.0 + 0.9 * cloud + 0.9 * streak) + vec3(bleach + 0.004 * speck);
#endif
float katA = 0.0;
#ifdef KATALOG
vec4 katM = katalogMotiv(vObj, vObjN);
katA = katM.a * (1.0 - wiped);
diffuseColor.rgb = mix(diffuseColor.rgb, katM.rgb, katA);
#endif
float seamDark = seamM * 0.24;
#ifdef CAP_INNEN
vec2 tape = capTape(vObj);
diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb * 1.45 + vec3(0.015), tape.x);
diffuseColor.rgb *= 1.0 - tape.y * 0.35;
#endif
#ifdef CAP_DETAIL
vec2 capD = capDetail(vObj);
seamDark += capD.y;
#endif
diffuseColor.rgb *= 1.0 - clamp(seamDark, 0.0, 0.8);
// Nähfaden: gestrichelt, heller als der Stoff
float dashArg = dot(vObj, vec3(0.83, 1.07, 0.91)) * uStich;
// Stiche nicht mehr auflösbar: gleichmäßiger Faden statt Treppenmuster
float dash = mix(smoothstep(-0.35, 0.25, sin(dashArg)), 0.6, smoothstep(0.9, 2.2, fwidth(dashArg)));
diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb * 1.75 + vec3(0.02), clamp(stitch * dash, 0.0, 1.0) * 0.85);`,
      )
      .replace(
        '#include <roughnessmap_fragment>',
        `#include <roughnessmap_fragment>
roughnessFactor = clamp(texelRoughness.g * uRough / 0.9, uRauMin, 1.0);
// Druckfarbe schließt das Gewebe: etwas glatter als der Stoff
roughnessFactor = mix(roughnessFactor, 0.62, katA * 0.7);`,
      )
      .replace(
        '#include <normal_fragment_maps>',
        `vec3 mapN = texture2D( normalMap, vNormalMapUv ).xyz * 2.0 - 1.0;
mapN.xy *= mix(1.0, fineK, 1.0 - vMask.g);
vec3 ribN = texture2D( uRib, vUv0 * uRibRepeat ).xyz * 2.0 - 1.0;
// Rippen in der Ferne ausblenden (sonst Moiré)
float ribK = 1.0 - smoothstep(0.15, 0.45, length(fwidth(vUv0 * uRibRepeat)));
ribN = normalize(mix(vec3(0.0, 0.0, 1.0), ribN, ribK));
mapN = normalize(mix(mapN, ribN, vMask.g));
mapN.xy *= normalScale * (1.0 + vMask.g * 0.8) * (1.0 - 0.65 * katA);
normal = normalize( tbn * mapN );
#ifdef NAHT
float seamH = -seamM * 0.0011 + stitch * (dash * 0.00032 - (1.0 - dash) * 0.00012);
#else
float seamH = -seamM * 0.0016;
#endif
#ifdef CAP_DETAIL
seamH += capD.x * 0.0007;
#endif
// grobe Baumwollstruktur nur angedeutet; große Falten kommen aus der Geometrie
seamH += (macroN - 0.5) * 0.0006 * uMacro * (1.0 - vMask.g) * (1.0 - katA);
// Druck liegt als dünne Schicht auf: weiche Kante im Licht
seamH += katA * 0.00018;
normal = seamNormal(-vViewPosition, normal, seamH);`,
      )
      .replace(
        '#include <aomap_fragment>',
        `#include <aomap_fragment>
float vao = mix(1.0, vMask.r, 0.85);
reflectedLight.indirectDiffuse *= vao;
reflectedLight.directDiffuse *= mix(1.0, vao, 0.45);
reflectedLight.indirectSpecular *= vao;
reflectedLight.indirectDiffuse *= uHell;
reflectedLight.indirectSpecular *= uHell;
// Strick (uFuge > 0): Rippentäler aus der Vertex-Verdeckung tief im Schatten, auch für Schimmer und Glanz
float fugeK = mix(1.0, smoothstep(0.45, 0.97, vMask.r), uFuge);
reflectedLight.directDiffuse *= fugeK;
reflectedLight.indirectDiffuse *= fugeK;
reflectedLight.directSpecular *= fugeK;
reflectedLight.indirectSpecular *= fugeK;
#ifdef USE_SHEEN
// Flaum-Schimmer nur auf den Rippenrücken, nicht in den Fugen
sheenSpecularDirect *= fugeK * fugeK;
sheenSpecularIndirect *= fugeK * fugeK;
#endif
// streifende Flanken ohne Glanzsaum (uKanteMatt > 0)
float streif = smoothstep(0.35, 0.95, 1.0 - saturate(abs(dot(normal, normalize(vViewPosition)))));
reflectedLight.directSpecular *= 1.0 - uKanteMatt * streif;
reflectedLight.indirectSpecular *= 1.0 - uKanteMatt * streif;
// Silhouette (Modul E): auch direktes Licht dämpfen, nur der Saum zur Kamera hin bleibt, dazu ein kühles Kantenlicht
float randW = pow(1.0 - saturate(abs(dot(normal, normalize(vViewPosition)))), 3.0);
reflectedLight.directDiffuse *= mix(uHell, 1.0, randW);
reflectedLight.directDiffuse += vec3(0.62, 0.71, 1.0) * 0.35 * pow(randW, 1.3) * (1.0 - uHell) * diffuseColor.a;`,
      )
  }
  m.customProgramCacheKey = () => `garment-${o.part}-${washed ? 'w' : 'n'}-${cap ? 'cap' : ''}-${capInnen ? 'ci' : ''}-${naht ? 'naht' : ''}-${kat ? (kat.hinten ? 'kh' : 'kv') : ''}`
  return m
}

export function createMetalMaterial(): THREE.MeshStandardMaterial {
  return new THREE.MeshStandardMaterial({ color: '#b4b7bd', metalness: 1, roughness: 0.34, name: 'metall' })
}
