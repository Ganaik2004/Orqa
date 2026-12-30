import { useCallback, useEffect, useState } from 'react'
import { browserLogin, checkAuthStatus } from '../api/client'

export type AuthStatus = 'loading' | 'unreachable' | 'unauthenticated' | 'authed'

export function useAuth() {
  const [status, setStatus] = useState<AuthStatus>('loading')

  const check = useCallback(async () => {
    setStatus(await checkAuthStatus())
  }, [])

  useEffect(() => {
    void check()
  }, [check])

  const login = useCallback(
    async (code: string) => {
      await browserLogin(code)
      await check()
    },
    [check],
  )

  return { status, login, retry: check }
}
