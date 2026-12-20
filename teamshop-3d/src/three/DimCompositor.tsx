import { useEffect, useMemo } from 'react'
import { useFrame, useThree } from '@react-three/fiber'
import * as THREE from 'three'

/** Ebene für alles, was in der Detailansicht unscharf und blass im Hintergrund bleibt. */
export const LAYER_HINTEN = 1

const quadVert = /* glsl */ `
varying vec2 vUv;
void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }`

/** Gaußähnliche Unschärfe über Mip-Stufen + 12 Abtastungen auf einem Ring. */
const quadFrag = /* glsl */ `
uniform sampler2D tMap;
uniform vec2 uTexel;
uniform float uRadius;
uniform float uOpacity;
varying vec2 vUv;
void main() {
  float lod = log2(max(uRadius * 0.5, 1.0));
  vec4 acc = textureLod(tMap, vUv, lod) * 0.28;
  float wsum = 0.28;
  for (int i = 0; i < 12; i++) {
    float a = float(i) * 0.5235988;
    for (int k = 1; k <= 2; k++) {
      float r = uRadius * float(k) * 0.5;
      vec2 o = vec2(cos(a), sin(a)) * r * uTexel;
      float w = k == 1 ? 0.06 : 0.025;
      acc += textureLod(tMap, vUv + o, lod) * w;
      wsum += w;
    }
  }
  vec4 c = acc / wsum;
  // Das Ziel ist linear und ohne Tonemapping: wie beim direkten Zeichnen umrechnen, sonst springt die Helligkeit
  float al = max(c.a, 1e-4);
  gl_FragColor = vec4(c.rgb / al, 1.0);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
  gl_FragColor = vec4(gl_FragColor.rgb * c.a * uOpacity, c.a * uOpacity);
}`

/**
 * Übernimmt das Rendern: Ist `dim` > 0, wird Ebene 1 (die übrigen Teile) in ein Ziel gerendert,
 * unscharf und mit sinkender Deckkraft gezeichnet, darüber Ebene 0 (das gewählte Teil) scharf.
 * Ein einziger Canvas, keine zweite Szene.
 */
export function DimCompositor({ dim }: { dim: { current: number } }) {
  const { gl, scene, camera, size } = useThree()
  const rt = useMemo(() => {
    const t = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter })
    t.texture.colorSpace = THREE.LinearSRGBColorSpace
    return t
  }, [])
  const quad = useMemo(() => {
    const mat = new THREE.ShaderMaterial({
      vertexShader: quadVert,
      fragmentShader: quadFrag,
      uniforms: { tMap: { value: rt.texture }, uTexel: { value: new THREE.Vector2() }, uRadius: { value: 0 }, uOpacity: { value: 1 } },
      depthTest: false,
      depthWrite: false,
      transparent: true,
      premultipliedAlpha: true,
      blending: THREE.CustomBlending,
      blendSrc: THREE.OneFactor,
      blendDst: THREE.OneMinusSrcAlphaFactor,
      toneMapped: true,
    })
    const m = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), mat)
    m.frustumCulled = false
    const s = new THREE.Scene()
    s.add(m)
    return { scene: s, mat, cam: new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1) }
  }, [rt])

  useEffect(() => {
    const dpr = gl.getPixelRatio()
    rt.setSize(Math.max(4, Math.round(size.width * dpr)), Math.max(4, Math.round(size.height * dpr)))
    quad.mat.uniforms.uTexel!.value.set(1 / (size.width * dpr), 1 / (size.height * dpr))
  }, [gl, rt, quad, size])

  // Lichter und Schattenkameras sehen beide Ebenen
  useEffect(() => {
    scene.traverse((o) => {
      const l = o as THREE.Light & { shadow?: THREE.LightShadow }
      if (l.isLight) {
        l.layers.enableAll()
        l.shadow?.camera.layers.enableAll()
      }
    })
  })

  useEffect(() => () => {
    rt.dispose()
    quad.mat.dispose()
  }, [rt, quad])

  useFrame(() => {
    const t = dim.current
    camera.layers.enable(0)
    camera.layers.enable(LAYER_HINTEN)
    if (t < 0.002) {
      gl.setRenderTarget(null)
      gl.render(scene, camera)
      return
    }
    const dpr = gl.getPixelRatio()
    camera.layers.set(LAYER_HINTEN)
    gl.setRenderTarget(rt)
    gl.setClearColor(0x000000, 0)
    gl.clear()
    gl.render(scene, camera)
    gl.setRenderTarget(null)
    gl.clear()
    quad.mat.uniforms.uRadius!.value = 20 * dpr * t
    quad.mat.uniforms.uOpacity!.value = 1 - 0.8 * t
    gl.render(quad.scene, quad.cam)
    camera.layers.set(0)
    const auto = gl.autoClear
    gl.autoClear = false
    gl.clearDepth()
    gl.render(scene, camera)
    gl.autoClear = auto
    camera.layers.enable(LAYER_HINTEN)
  }, 1)
  return null
}

/** Setzt ein Objekt samt Kindern auf eine Ebene (0 = scharf, LAYER_HINTEN = Hintergrund). */
export function setLayer(root: THREE.Object3D, layer: number) {
  root.traverse((o) => o.layers.set(layer))
}
