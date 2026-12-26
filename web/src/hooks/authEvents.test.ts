// @vitest-environment node
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { notifyAuthExpired, setAuthExpiredListener } from './authEvents'

describe('authEvents', () => {
  beforeEach(() => setAuthExpiredListener(null))

  it('notifies the registered listener', () => {
    const listener = vi.fn()
    setAuthExpiredListener(listener)
    notifyAuthExpired()
    expect(listener).toHaveBeenCalledTimes(1)
  })

  it('is silent when no listener is registered', () => {
    expect(() => notifyAuthExpired()).not.toThrow()
  })

  it('detaches a cleared listener', () => {
    const listener = vi.fn()
    setAuthExpiredListener(listener)
    setAuthExpiredListener(null)
    notifyAuthExpired()
    expect(listener).not.toHaveBeenCalled()
  })
})
