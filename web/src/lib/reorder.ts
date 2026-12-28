export interface SortableItem {
  id: string
  sortOrder: number
}

export interface ReorderResult {
  id: string
  sortOrder: number
}

// The drag-sort math. When the item at `fromIndex` moves to `toIndex`, give
// it the number halfway between its two new neighbors (fractional midpoint —
// one row written, no renumbering). At the edges we step 1.0 past the single
// neighbor. Returns null when nothing would change.
export function reorderSortOrder(
  items: SortableItem[],
  fromIndex: number,
  toIndex: number,
): ReorderResult | null {
  if (fromIndex === toIndex) return null
  if (fromIndex < 0 || toIndex < 0 || fromIndex >= items.length || toIndex >= items.length) {
    return null
  }

  const moved = items[fromIndex]
  const reordered = [...items]
  reordered.splice(fromIndex, 1)
  reordered.splice(toIndex, 0, moved)

  const newIndex = reordered.findIndex((item) => item.id === moved.id)
  const prev = newIndex > 0 ? reordered[newIndex - 1].sortOrder : null
  const next = newIndex < reordered.length - 1 ? reordered[newIndex + 1].sortOrder : null

  let sortOrder: number
  if (prev !== null && next !== null) {
    sortOrder = (prev + next) / 2
  } else if (prev !== null) {
    sortOrder = prev + 1
  } else if (next !== null) {
    sortOrder = next - 1
  } else {
    return null
  }

  return { id: moved.id, sortOrder }
}
