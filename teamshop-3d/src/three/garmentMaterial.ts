import * as THREE from 'three'
import stoffe from '../data/stoffe.json'

export type FabricName = keyof typeof stoffe

interface FabricMeta {
  tile: number
  roughness: number
  sheen: number
}

const loader = new THREE.TextureLoader()
const cache = new Map<string, THREE.Texture>()

function tex(url: string, srgb = false): THREE.Texture {
  let t = cache.get(url)
  if (!t) {
    t = loader.load(url)
    t.wrapS = t.wrapT = THREE.RepeatWrapping
    t.anisotropy = 8
    t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace
    cache.set(url, t)
  }
  return t
}

const base = import.meta.env.BASE_URL

export function fabricMeta(name: string): FabricMeta {
  const m = (stoffe as unknown as Record<string, FabricMeta>)[name]
  if (!m) throw new Error(`Stoff ${name} fehlt in stoffe.json`)
  return m
}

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
}

export function createGarmentUniforms(): GarmentUniforms {
  return {
    uTime: { value: 0 },
    uSway: { value: 0 },
    uWipe: { value: 0 },
    uWipeColor: { value: new THREE.Color() },
    uWipeRange: { value: new THREE.Vector2(-0.8, 0.2) },
    uWipeActive: { value: 0 },
  }
}

/** GLSL: Kante des Farbwechsels mit Welle und "Fingern" (von unten nach oben). */
export const WIPE_GLSL = /* glsl */ `
uniform float uWipe;
uniform vec2 uWipeRange;
uniform float uWipeActive;
uniform float uTime;
float wipeEdge(vec3 p) {
  float h = mix(uWipeRange.x - 0.06, uWipeRange.y + 0.08, uWipe);
  float wave = 0.012 * sin(p.x * 31.0 + uTime * 3.1) + 0.007 * sin(p.x * 67.0 - uTime * 2.3);
  float fingers = 0.045 * pow(max(0.0, sin(p.x * 23.0 + 1.3)), 8.0) * (1.0 - abs(uWipe * 2.0 - 1.0));
  return h + wave + fingers;
}
// 1 = schon umgefärbt (unterhalb der Kante)
float wipeMask(vec3 p) {
  if (uWipeActive < 0.5) return 0.0;
  return 1.0 - smoothstep(-0.002, 0.002, p.y - wipeEdge(p));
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
}

export interface GarmentMaterialOptions {
  color: string
  fabric: string
  part: Part
  uniforms: GarmentUniforms
  cap?: CapShape
}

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
uniform vec3 uEyelet[4];
vec2 capDetail(vec3 p) {
  float rr = (p.x / uCapR.x) * (p.x / uCapR.x) + (p.z / uCapR.y) * (p.z / uCapR.y);
  float fade = 1.0 - smoothstep(0.972, 0.99, rr);
  if (fade <= 0.0) return vec2(0.0);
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
  return vec2(h, dark) * fade;
}
`

/**
 * Stoffmaterial: Physical + Sheen, Stoff-Normalmap (Kachel nach echter Größe), Rauheit/AO aus ORM,
 * Vertexfarbe R = AO, G = Bündchen (Rippen-Normalmap), B = Naht (Rille per Ableitung).
 */
export function createGarmentMaterial(o: GarmentMaterialOptions): THREE.MeshPhysicalMaterial {
  const meta = fabricMeta(o.fabric)
  const repeat = UV_UNIT / meta.tile
  const normal = tex(`${base}stoffe/${o.fabric}-n.webp`).clone()
  const orm = tex(`${base}stoffe/${o.fabric}-orm.webp`).clone()
  for (const t of [normal, orm]) {
    t.repeat.set(repeat, repeat)
    t.needsUpdate = true
  }
  const rib = tex(`${base}stoffe/rippe-n.webp`)
  const ribRepeat = UV_UNIT / fabricMeta('_rippe').tile

  const color = new THREE.Color(o.color)
  const shade = o.part === 'innen' ? 0.42 : o.part === 'unterschirm' ? 0.82 : 1
  if (o.part === 'band') color.set('#1d1e22')
  color.multiplyScalar(shade)

  const m = new THREE.MeshPhysicalMaterial({
    color,
    roughness: 1,
    roughnessMap: orm,
    aoMap: orm,
    aoMapIntensity: 0.6,
    normalMap: normal,
    normalScale: new THREE.Vector2(0.55, 0.55),
    sheen: o.part === 'innen' ? 0.15 : meta.sheen,
    sheenRoughness: 0.55,
    sheenColor: new THREE.Color(o.color).lerp(new THREE.Color('#ffffff'), 0.35),
    side: o.part === 'stoff' ? THREE.FrontSide : THREE.DoubleSide,
  })
  m.name = o.part
  const u = o.uniforms
  const washed = o.fabric.startsWith('washed')
  const variation = washed ? 0.05 : 0.1
  const cap = o.part === 'stoff' && o.cap ? o.cap : undefined

  m.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, u, {
      uRib: { value: rib },
      uRibRepeat: { value: ribRepeat },
      uOrm: { value: orm },
      uOrmRepeat: { value: repeat },
      uVariation: { value: variation },
      uRough: { value: meta.roughness },
      uCapR: { value: new THREE.Vector3(cap?.rx ?? 1, cap?.ry ?? 1, cap?.h ?? 1) },
      uEyelet: { value: cap ? capEyelets(cap) : [0, 1, 2, 3].map(() => new THREE.Vector3(99, 99, 99)) },
    })
    if (cap) shader.defines = { ...shader.defines, CAP_DETAIL: '' }
    if (washed) shader.defines = { ...shader.defines, WASHED: '' }
    shader.vertexShader = shader.vertexShader
      .replace(
        '#include <common>',
        `#include <common>
uniform float uSway;
uniform float uTime;
attribute vec4 color;
varying vec4 vMask;
varying vec2 vUv0;
varying vec3 vObj;`,
      )
      .replace(
        '#include <begin_vertex>',
        `#include <begin_vertex>
vMask = color;
vUv0 = uv;
// Stoff schwingt: unten mehr als am Bügel
float hang = clamp(-position.y, 0.0, 1.0);
transformed.x += sin(uTime * 2.1 + position.y * 5.0) * uSway * hang * hang * 0.6;
transformed.z += sin(uTime * 1.7 + position.y * 4.0 + position.x * 3.0) * uSway * hang * 0.35;
vObj = position;`,
      )
    shader.fragmentShader = shader.fragmentShader
      .replace(
        '#include <common>',
        `#include <common>
varying vec4 vMask;
varying vec2 vUv0;
varying vec3 vObj;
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
  p = fract(p * 0.3183099 + 0.1);
  p *= 17.0;
  return fract(p.x * p.y * p.z * (p.x + p.y + p.z));
}
float vnoise(vec3 x) {
  vec3 i = floor(x); vec3 f = fract(x); f = f * f * (3.0 - 2.0 * f);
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
float wiped = wipeMask(vObj);
${o.part === 'band' ? '' : `diffuseColor.rgb = mix(diffuseColor.rgb, uWipeColor * ${shade.toFixed(3)}, wiped);`}
float var = texture2D(uOrm, vUv0 * uOrmRepeat).b * 2.0 - 1.0;
diffuseColor.rgb *= 1.0 + var * uVariation;
#ifdef WASHED
// Garment-Dye-Wäsche: großflächig weiche Aufhellung, an Nähten, Saum und Kanten stärker ausgebleicht
// feine Sprenkel (1-3 cm) wie im Katalogfoto, dazu sehr flache großflächige Wolken
float n1 = vnoise(vObj * 5.0);
float mott = vnoise(vObj * 38.0 + 3.1) * 0.55 + vnoise(vObj * 140.0 + 9.7) * 0.45;
float bleach = 0.016 * smoothstep(0.3, 0.9, n1) + 0.032 * smoothstep(0.35, 0.95, mott) + vMask.b * 0.075 + (1.0 - vMask.r) * 0.02;
diffuseColor.rgb = diffuseColor.rgb * (0.88 + 0.24 * mott) + vec3(bleach);
#endif
float seamDark = vMask.b * 0.18;
#ifdef CAP_DETAIL
vec2 capD = capDetail(vObj);
seamDark += capD.y;
#endif
diffuseColor.rgb *= 1.0 - clamp(seamDark, 0.0, 0.8);`,
      )
      .replace(
        '#include <roughnessmap_fragment>',
        `#include <roughnessmap_fragment>
roughnessFactor = clamp(texelRoughness.g * uRough / 0.9, 0.3, 1.0);`,
      )
      .replace(
        '#include <normal_fragment_maps>',
        `vec3 mapN = texture2D( normalMap, vNormalMapUv ).xyz * 2.0 - 1.0;
vec3 ribN = texture2D( uRib, vUv0 * uRibRepeat ).xyz * 2.0 - 1.0;
mapN = normalize(mix(mapN, ribN, vMask.g));
mapN.xy *= normalScale * (1.0 + vMask.g * 0.8);
normal = normalize( tbn * mapN );
float seamH = -vMask.b * 0.0016;
#ifdef CAP_DETAIL
seamH += capD.x * 0.0007;
#endif
normal = seamNormal(-vViewPosition, normal, seamH);`,
      )
      .replace(
        '#include <aomap_fragment>',
        `#include <aomap_fragment>
float vao = mix(1.0, vMask.r, 0.85);
reflectedLight.indirectDiffuse *= vao;
reflectedLight.directDiffuse *= mix(1.0, vao, 0.45);
reflectedLight.indirectSpecular *= vao;`,
      )
  }
  m.customProgramCacheKey = () => `garment-${o.part}-${washed ? 'w' : 'n'}-${cap ? 'cap' : ''}`
  return m
}

export function createMetalMaterial(): THREE.MeshStandardMaterial {
  return new THREE.MeshStandardMaterial({ color: '#d9dadc', metalness: 1, roughness: 0.28, name: 'metall' })
}
