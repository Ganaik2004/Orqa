import { beforeEach, describe, expect, it, vi } from 'vitest'
import { act, renderHook, waitFor } from '@testing-library/react'
import { useRealtime, statusLabel } from './useRealtime'
import { useServerStore } from '../store/store'
import { setAuthExpiredListener } from './authEvents'
import type { ServerMessage } from '../api/ws'

vi.mock('../api/ws', () => {
  const WsClient = vi.fn()
  WsClient.mockImplementation(function (
    this: FakeInstance,
    url: string,
    events: FakeInstance['events'],
  ) {
    this.url = url
    this.events = events
    this.start = vi.fn()
    this.stop = vi.fn()
  })
  return { WsClient }
})

vi.mock('../api/client', () => ({
  listProjects: vi.fn().mockResolvedValue([]),
  listWorktrees: vi.fn().mockResolvedValue([]),
  listSessions: vi.fn().mockResolvedValue([]),
}))

import { WsClient } from '../api/ws'
import { listProjects } from '../api/client'

interface FakeInstance {
  url: string
  start: ReturnType<typeof vi.fn>
  stop: ReturnType<typeof vi.fn>
  events: {
    onOpen?: () => void
    onMessage: (message: ServerMessage) => void
    onClose?: (code: number, reason: string) => void
  }
}

function latestInstance(): FakeInstance {
  const instances = vi.mocked(WsClient).mock.instances
  expect(instances.length).toBeGreaterThan(0)
  return instances[instances.length - 1] as unknown as FakeInstance
}

const session = {
  id: 's1', projectId: 'p1', isMain: false, sortOrder: 0, type: 'terminal' as const,
  tmuxName: 'orqa-s1', useTmux: true, state: 'working' as const, lastTransitionAt: '2026-01-01T00:00:00Z',
}

beforeEach(() => {
  vi.mocked(WsClient).mockClear()
  vi.mocked(listProjects).mockClear()
  useServerStore.setState({ projects: [], worktrees: [], sessions: [], loading: false, error: null })
  setAuthExpiredListener(null)
})

describe('useRealtime', () => {
  it('starts connecting, turns online on open, and reloads', async () => {
    const { result } = renderHook(() => useRealtime())
    expect(result.current).toBe('connecting')

    act(() => latestInstance().events.onOpen?.())

    expect(result.current).toBe('online')
    await waitFor(() => expect(listProjects).toHaveBeenCalled())
  })

  it('applies messages into the store', () => {
    useServerStore.setState({ projects: [], worktrees: [], sessions: [session], loading: false, error: null })
    renderHook(() => useRealtime())

    act(() => {
      latestInstance().events.onMessage({ type: 'session:state', sessionId: 's1', state: 'exited' })
    })

    expect(useServerStore.getState().sessions[0].state).toBe('exited')
  })

  it('a plain drop shows offline', () => {
    const { result } = renderHook(() => useRealtime())
    act(() => latestInstance().events.onOpen?.())
    act(() => latestInstance().events.onClose?.(1006, 'network'))
    expect(result.current).toBe('offline')
  })

  it('close code 4401 raises the expiry signal', () => {
    const listener = vi.fn()
    setAuthExpiredListener(listener)
    renderHook(() => useRealtime())

    act(() => latestInstance().events.onOpen?.())
    act(() => latestInstance().events.onClose?.(4401, 'Session expired or revoked'))

    expect(listener).toHaveBeenCalledTimes(1)
  })

  it('unmounting stops the client', () => {
    const { unmount } = renderHook(() => useRealtime())
    const instance = latestInstance()
    unmount()
    expect(instance.stop).toHaveBeenCalledTimes(1)
  })
})

describe('statusLabel', () => {
  it('is silent when online', () => {
    expect(statusLabel('online')).toBeUndefined()
  })

  it('names the other states', () => {
    expect(statusLabel('connecting')).toBe('● connecting…')
    expect(statusLabel('offline')).toBe('● offline — reconnecting…')
  })
})
