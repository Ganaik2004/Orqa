import { useCallback, useEffect, useRef, useState } from 'react'
import { checkAuthStatus } from '../api/client'
import { setAuthExpiredListener } from './authEvents'

export type AuthStatus = 'loading' | 'authed' | 'unauthenticated' | 'unreachable'

// Backoff: 2s, 4s, 8s ... capped at 15s while the daemon is unreachable; a
// fixed 5s while merely unauthenticated. Ported from the reference's
// delayFor — waiting longer each try protects a slow daemon from a retry
// storm, and the cap keeps the wait humane.
function delayFor(status: AuthStatus, attempt: number): number {
  if (status === 'unreachable') return Math.min(2000 * 2 ** attempt, 15000)
  return 5000
}

// One hook, four states, three rules:
// 1. The first check runs once, on mount.
// 2. A late answer must never knock an already-authed user back to login.
// 3. While not authed, re-ask on a backoff timer AND whenever the tab gains
//    focus, so a daemon that comes back is noticed without a reload.
export function useAuth() {
  const [status, setStatus] = useState<AuthStatus>('loading')
  const checkedRef = useRef(false)
  const inFlightRef = useRef(false)

  const recheck = useCallback(async () => {
    if (inFlightRef.current) return
    inFlightRef.current = true
    let result: AuthStatus
    try {
      result = await checkAuthStatus()
    } finally {
      inFlightRef.current = false
    }
    setStatus((prev) => (prev === 'authed' ? prev : result))
  }, [])

  useEffect(() => {
    if (checkedRef.current) return
    checkedRef.current = true
    void recheck()
  }, [recheck])

  // The socket's 4401 close raises the global expiry signal; this hook is
  // the one listener. A deliberate knock-down, unlike the late-recheck
  // guard above: expiry is an event, not a stale answer.
  useEffect(() => {
    setAuthExpiredListener(() => setStatus('unauthenticated'))
    return () => setAuthExpiredListener(null)
  }, [])

  useEffect(() => {
    if (status !== 'unreachable' && status !== 'unauthenticated') return
    let cancelled = false
    let attempt = 0
    let timer: ReturnType<typeof setTimeout>
    const trigger = () => {
      void recheck()
    }
    const onVisible = () => {
      if (document.visibilityState === 'visible') trigger()
    }
    const tick = async () => {
      await recheck()
      if (cancelled) return
      timer = setTimeout(tick, delayFor(status, ++attempt))
    }
    timer = setTimeout(tick, delayFor(status, 0))
    document.addEventListener('visibilitychange', onVisible)
    window.addEventListener('focus', onVisible)
    return () => {
      cancelled = true
      clearTimeout(timer)
      document.removeEventListener('visibilitychange', onVisible)
      window.removeEventListener('focus', onVisible)
    }
  }, [status, recheck])

  const onLoginSuccess = useCallback(() => {
    setStatus('authed')
  }, [])

  return {
    status,
    authed: status === 'authed',
    loading: status === 'loading',
    onLoginSuccess,
  }
}
