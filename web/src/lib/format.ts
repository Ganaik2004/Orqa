// Small pure helpers shared across the UI — ported from the reference utils.

export function middleTrunc(s: unknown, max: number): string {
  const str = String(s)
  if (str.length <= max) return str
  const keep = Math.floor((max - 1) / 2)
  return str.slice(0, keep) + '…' + str.slice(str.length - (max - keep))
}

export function absTime(ts: string): string {
  try {
    return new Date(ts).toLocaleString()
  } catch {
    return String(ts)
  }
}

export function relTime(ts: string): string {
  const d = Math.max(0, Date.now() - new Date(ts).getTime())
  const s = Math.floor(d / 1000)
  if (s < 8) return 'just now'
  if (s < 60) return `${s}s ago`
  const m = Math.floor(s / 60)
  if (m < 60) return `${m}m ago`
  const h = Math.floor(m / 60)
  if (h < 24) return `${h}h ago`
  const dd = Math.floor(h / 24)
  if (dd < 30) return `${dd}d ago`
  return new Date(ts).toLocaleDateString()
}

export async function copyText(text: string): Promise<boolean> {
  try {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      await navigator.clipboard.writeText(text)
      return true
    }
  } catch {
    /* fall through */
  }
  try {
    const ta = document.createElement('textarea')
    ta.value = text
    ta.style.position = 'fixed'
    ta.style.opacity = '0'
    document.body.appendChild(ta)
    ta.select()
    const ok = document.execCommand('copy')
    document.body.removeChild(ta)
    return ok
  } catch {
    return false
  }
}
