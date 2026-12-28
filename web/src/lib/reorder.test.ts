import { describe, expect, it } from 'vitest'
import { reorderSortOrder } from './reorder'

const items = [
  { id: 'a', sortOrder: 1 },
  { id: 'b', sortOrder: 2 },
  { id: 'c', sortOrder: 3 },
]

describe('reorderSortOrder', () => {
  it('returns null when nothing moves', () => {
    expect(reorderSortOrder(items, 1, 1)).toBeNull()
  })

  it('uses the midpoint between two neighbors', () => {
    expect(reorderSortOrder(items, 0, 1)).toEqual({ id: 'a', sortOrder: 2.5 })
  })

  it('steps past a single top neighbor', () => {
    expect(reorderSortOrder(items, 2, 0)).toEqual({ id: 'c', sortOrder: 0 })
  })

  it('steps past a single bottom neighbor', () => {
    expect(reorderSortOrder(items, 0, 2)).toEqual({ id: 'a', sortOrder: 4 })
  })
})
