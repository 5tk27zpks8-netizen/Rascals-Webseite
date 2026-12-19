import { forwardRef, useState, type ReactNode } from 'react'
import type * as THREE from 'three'
import type { CatalogProduct } from '../data/catalog'
import { Garment, type Lod } from './Garment'
import type { GarmentUniforms } from './garmentMaterial'

interface Props {
  product: CatalogProduct
  lod?: Lod
  uniforms?: GarmentUniforms
  wipeTo?: CatalogProduct | null
  onReady?: () => void
  /** Drehung des Körpers (Bügel + Teil); der Haken bleibt stehen */
  bodyRef?: React.Ref<THREE.Group>
  children?: ReactNode
}

/** Teil am Bügel: Haken fest, Körper drehbar. Teile ohne Bügel (Caps, Accessoires) haben keinen Haken. */
export const HangingGarment = forwardRef<THREE.Group, Props>(function HangingGarment({ product, lod = 'detail', uniforms, wipeTo, onReady, bodyRef, children }, ref) {
  const [hook, setHook] = useState<THREE.Object3D | null>(null)
  return (
    <group ref={ref}>
      {hook && <primitive object={hook} />}
      <group ref={bodyRef}>
        <Garment product={product} lod={lod} uniforms={uniforms} wipeTo={wipeTo ?? null} onReady={onReady} onHook={setHook} />
        {children}
      </group>
    </group>
  )
})
