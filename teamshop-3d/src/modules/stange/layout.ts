import { baseInfo } from '../../three/Garment'
import type { CatalogProduct } from '../../data/catalog'

/** Höhe der Stange in Weltkoordinaten (Kamera schaut auf y = 0). */
export const RAIL_Y = 0.6
/** Abstand der Teile im Profil (Meter); gefüllte Oberteile sind rund 25 cm tief. */
export const SPACING = 0.24
/** Platz, den die Nachbarn beim Drehen zur Front freimachen (≈ halbe Teilbreite). */
export const SHIFT = 0.27
/** Kamera der Stange */
export const CAMERA = { fov: 30, z: 3.3, y: 0.05 }

export interface ItemDims {
  /** Abstand Hakenspitze → unterster Punkt */
  height: number
  /** Hakenspitze über dem Ursprung des Modells */
  top: number
  /** Mitte zwischen Hakenspitze und Saum, relativ zum Ursprung */
  centerY: number
  hasHook: boolean
}

export function dims(p: CatalogProduct): ItemDims {
  const info = baseInfo[p.base]!
  const hasHook = info.kind === 'top'
  // Teile ohne Bügel (Caps) hängen an einer kurzen Schlaufe 12 cm unter der Stange
  const top = hasHook ? info.bbox.max[1]! : info.bbox.max[1]! + 0.12
  const bottom = info.bbox.min[1]!
  return { height: top - bottom, top, centerY: (top + bottom) / 2, hasHook }
}
