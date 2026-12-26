// The one-way bridge for "your session expired": the socket lives deep in
// the workspace and cannot touch App's auth state, so it raises a global
// signal here and useAuth listens. One listener is enough — only App runs
// useAuth, and the contract says exactly one slot.
type Listener = () => void

let listener: Listener | null = null

export function setAuthExpiredListener(next: Listener | null): void {
  listener = next
}

export function notifyAuthExpired(): void {
  listener?.()
}
