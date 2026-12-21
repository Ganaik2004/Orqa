import { useCallback, useEffect, useRef, useState } from 'react'
import { checkAuthStatus } from '../api/client'

export type AuthStatus = 'loading' | 'authed' | 'unauthenticated' | 'unreachable'

// While not logged in we re-ask the daemon on this rhythm. A fixed wait is
// enough for P7; module 7 grows it into a backoff (waiting longer each try).
const RETRY_DELAY_MS = 5000

// One hook, four states, three rules:
// 1. The first check runs once, on mount.
// 2. A late answer must never knock an already-authed user back to login
//    (a slow first check finishing after a successful login would do that).
// 3. While not authed, keep re-asking, so a daemon that was down and comes
//    back is noticed without the user reloading.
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

  useEffect(() => {
    if (status !== 'unreachable' && status !== 'unauthenticated') return
    const timer = setTimeout(() => {
      void recheck()
    }, RETRY_DELAY_MS)
    return () => clearTimeout(timer)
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
