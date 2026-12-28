import { describe, expect, it } from 'vitest'
import { nachbar } from '../../src/modules/stange/nachbar'
import { motion, physics, reducedCrossfade } from '../../src/motion/tokens'
import type { CatalogProduct } from '../../src/data/catalog'

const teile = ['a', 'b', 'c'].map((id) => ({ id }) as CatalogProduct)

describe('Stange', () => {
  it('Nachbar läuft am Ende nicht über', () => {
    expect(nachbar(teile, 'b', 1)).toBe('c')
    expect(nachbar(teile, 'b', -1)).toBe('a')
    expect(nachbar(teile, 'c', 1)).toBeNull()
    expect(nachbar(teile, 'a', -1)).toBeNull()
    expect(nachbar(teile, 'x', 1)).toBeNull()
  })

  it('Motion-Tokens sind vollständig und plausibel', () => {
    for (const [name, t] of Object.entries(motion)) {
      expect(t.duration, name).toBeGreaterThan(0)
      expect(t.duration, name).toBeLessThanOrEqual(2)
      expect(t.ease, name).toMatch(/^(power\d|expo|none|sine|back|circ)/)
    }
    expect(motion.infoIn.startAt).toBeLessThan(motion.flight.duration)
    expect(physics.dimOpacity).toBeGreaterThan(0)
    expect(physics.dimOpacity).toBeLessThan(1)
    expect(reducedCrossfade.duration).toBeLessThan(motion.hoverTurn.duration)
  })
})
