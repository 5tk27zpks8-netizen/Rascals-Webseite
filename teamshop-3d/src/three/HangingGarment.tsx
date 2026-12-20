import { forwardRef, useCallback, useState, type ReactNode } from 'react'
import * as THREE from 'three'
import type { CatalogProduct } from '../data/catalog'
import { Garment, type Lod } from './Garment'
import type { GarmentUniforms } from './garmentMaterial'

/** Lage des Hakens im Modell: Achse (x, z) und oberster Punkt (y) */
export interface HookFit {
  x: number
  z: number
  top: number
}

interface Props {
  product: CatalogProduct
  lod?: Lod
  uniforms?: GarmentUniforms
  wipeTo?: CatalogProduct | null
  onReady?: () => void
  /** Drehung des Körpers (Bügel + Teil); der Haken bleibt stehen */
  bodyRef?: React.Ref<THREE.Group>
  /** Ursprung auf die Hakenachse legen: das Teil dreht dann um den Haken, wie an einer echten Stange */
  pivotOnHook?: boolean
  onHookFit?: (fit: HookFit | null) => void
  children?: ReactNode
}

function measure(hook: THREE.Object3D): HookFit {
  hook.updateMatrixWorld(true)
  const box = new THREE.Box3().setFromObject(hook)
  const c = box.getCenter(new THREE.Vector3())
  return { x: c.x, z: c.z, top: box.max.y }
}

/** Teil am Bügel: Haken fest, Körper drehbar. Teile ohne Bügel (Caps, Accessoires) haben keinen Haken. */
export const HangingGarment = forwardRef<THREE.Group, Props>(function HangingGarment(
  { product, lod = 'detail', uniforms, wipeTo, onReady, bodyRef, pivotOnHook = false, onHookFit, children },
  ref,
) {
  const [hook, setHook] = useState<THREE.Object3D | null>(null)
  const [fit, setFit] = useState<HookFit | null>(null)
  const onHook = useCallback(
    (h: THREE.Object3D | null) => {
      setHook(h)
      const f = h ? measure(h) : null
      setFit(f)
      onHookFit?.(f)
    },
    [onHookFit],
  )
  // Achse des Hakens (Hoodies: vor dem Teil, durch die Kapuze) als Drehpunkt
  const off: [number, number, number] = pivotOnHook && fit ? [-fit.x, 0, -fit.z] : [0, 0, 0]
  return (
    <group ref={ref}>
      {hook && (
        <group position={off}>
          <primitive object={hook} />
        </group>
      )}
      <group ref={bodyRef}>
        <group position={off}>
          <Garment product={product} lod={lod} uniforms={uniforms} wipeTo={wipeTo ?? null} onReady={onReady} onHook={onHook} />
          {children}
        </group>
      </group>
    </group>
  )
})
