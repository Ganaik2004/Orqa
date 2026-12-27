import { act, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import type { SessionState } from '../../api/types'
import { WsClient } from '../../api/ws'
import type { WsLike } from '../../api/ws'
import { TerminalPane } from './TerminalPane'

// The seam: a fake Terminal with exactly the methods we use, so the unit
// tests never need a real canvas. vi.hoisted lifts the fakes above the
// hoisted vi.mock factories.
const h = vi.hoisted(() => {
  const calls = {
    open: vi.fn(),
    write: vi.fn(),
    dispose: vi.fn(),
    reset: vi.fn(),
    loadAddon: vi.fn(),
    fit: vi.fn(),
    onDataHandler: null as ((data: string) => void) | null,
    onDataDispose: vi.fn(),
    onResizeHandler: null as ((size: { cols: number; rows: number }) => void) | null,
    onResizeDispose: vi.fn(),
    lastOptions: null as Record<string, unknown> | null,
  }
  class FakeTerminal {
    options: Record<string, unknown> = {}
    unicode: { activeVersion: string } | undefined = { activeVersion: '6' }
    cols = 80
    rows = 24
    constructor(options: Record<string, unknown>) {
      calls.lastOptions = options
    }
    open = calls.open
    write = calls.write
    dispose = calls.dispose
    reset = calls.reset
    loadAddon = calls.loadAddon
    onData(handler: (data: string) => void) {
      calls.onDataHandler = handler
      return { dispose: calls.onDataDispose }
    }
    onResize(handler: (size: { cols: number; rows: number }) => void) {
      calls.onResizeHandler = handler
      return { dispose: calls.onResizeDispose }
    }
  }
  class FakeFitAddon {
    fit = calls.fit
  }
  class FakeUnicode11Addon {}
  return { calls, FakeTerminal, FakeFitAddon, FakeUnicode11Addon }
})

vi.mock('@xterm/xterm', () => ({ Terminal: h.FakeTerminal }))
vi.mock('@xterm/addon-fit', () => ({ FitAddon: h.FakeFitAddon }))
vi.mock('@xterm/addon-unicode11', () => ({ Unicode11Addon: h.FakeUnicode11Addon }))

class FakeSocket implements WsLike {
  readyState = 1
  sent: string[] = []
  onopen: (() => void) | null = null
  onmessage: ((event: { data: string }) => void) | null = null
  onclose: ((event: { code: number; reason: string }) => void) | null = null
  send(data: string): void {
    this.sent.push(data)
  }
  close(code = 1000, reason = ''): void {
    this.onclose?.({ code, reason })
  }
  opened(): void {
    this.onopen?.()
  }
  deliver(text: string): void {
    this.onmessage?.({ data: text })
  }
}

const clients: WsClient[] = []

// Deterministic timing (the ws.test.ts recipe): backoff 1000/2000 capped
// 8000, jitter fixed at 1.0, so a reconnect lands at exactly 1000 ms.
function makeClient(): { client: WsClient; sockets: FakeSocket[] } {
  const sockets: FakeSocket[] = []
  const client = new WsClient(
    '/ws',
    { onMessage: () => {} },
    { heartbeatMs: 1000, baseDelayMs: 1000, maxDelayMs: 8000, random: () => 0.5 },
    () => {
      const socket = new FakeSocket()
      sockets.push(socket)
      return socket
    },
  )
  clients.push(client)
  client.start()
  return { client, sockets }
}

function renderPane(client: WsClient, state: SessionState = 'working') {
  return render(<TerminalPane sessionId="s1" sessionState={state} client={client} />)
}

beforeEach(() => {
  h.calls.open.mockClear()
  h.calls.write.mockClear()
  h.calls.dispose.mockClear()
  h.calls.reset.mockClear()
  h.calls.loadAddon.mockClear()
  h.calls.fit.mockClear()
  h.calls.onDataDispose.mockClear()
  h.calls.onDataHandler = null
  h.calls.onResizeDispose.mockClear()
  h.calls.onResizeHandler = null
  h.calls.lastOptions = null
  // jsdom has no ResizeObserver; the component only needs observe/disconnect.
  globalThis.ResizeObserver = class {
    observe = vi.fn()
    unobserve = vi.fn()
    disconnect = vi.fn()
  }
})

afterEach(() => {
  clients.splice(0).forEach((client) => client.stop())
  vi.useRealTimers()
})

describe('TerminalPane', () => {
  it('opens the session after subscribing to output', () => {
    const { client, sockets } = makeClient()
    sockets[0].opened()
    renderPane(client)

    // The first bytes out are the open, at the terminal's own size.
    expect(sockets[0].sent).toEqual(['{"type":"session:open","sessionId":"s1","cols":80,"rows":24}'])

    // And a chunk delivered after the open finds the listener waiting.
    sockets[0].deliver('{"type":"session:output","sessionId":"s1","chunk":"hi"}')
    expect(h.calls.write).toHaveBeenCalledWith('hi')
  })

  it('writes chunks straight into the terminal, filtered by session', () => {
    const { client, sockets } = makeClient()
    sockets[0].opened()
    renderPane(client)

    sockets[0].deliver('{"type":"session:output","sessionId":"other","chunk":"noise"}')
    expect(h.calls.write).not.toHaveBeenCalled()

    sockets[0].deliver('{"type":"session:output","sessionId":"s1","chunk":"real"}')
    expect(h.calls.write).toHaveBeenCalledWith('real')
  })

  it('forwards keystrokes and filters xterm auto-responses', () => {
    const { client, sockets } = makeClient()
    sockets[0].opened()
    renderPane(client)

    const handler = h.calls.onDataHandler
    expect(handler).not.toBeNull()
    handler?.('\u001b[?1;2c') // DA1 answer: machine talk, must be dropped
    expect(sockets[0].sent).toHaveLength(1) // only the open went out

    handler?.('n')
    expect(sockets[0].sent.at(-1)).toBe('{"type":"session:input","sessionId":"s1","data":"n"}')
  })

  it('sends the resize only after the view is open', () => {
    const { client, sockets } = makeClient()
    sockets[0].opened()
    renderPane(client)

    expect(sockets[0].sent).toHaveLength(1) // just the open, no early resize

    h.calls.onResizeHandler?.({ cols: 120, rows: 30 })
    expect(sockets[0].sent.at(-1)).toBe(
      '{"type":"session:resize","sessionId":"s1","cols":120,"rows":30}',
    )
  })

  it('reopens with a fresh terminal when the line heals', () => {
    vi.useFakeTimers()
    const { client, sockets } = makeClient()
    sockets[0].opened()
    renderPane(client)
    expect(sockets[0].sent[0]).toContain('session:open')

    act(() => sockets[0].close(1006, 'drop'))
    vi.advanceTimersByTime(1000)
    expect(sockets).toHaveLength(2)

    act(() => sockets[1].opened())

    expect(h.calls.reset).toHaveBeenCalledOnce()
    expect(sockets[1].sent).toEqual(['{"type":"session:open","sessionId":"s1","cols":80,"rows":24}'])
  })

  it('shows a connecting layer until the session opens', () => {
    const { client, sockets } = makeClient()
    sockets[0].opened()
    renderPane(client)

    expect(screen.getByText('Connecting…')).toBeTruthy()

    act(() => sockets[0].deliver('{"type":"session:opened","sessionId":"s1"}'))
    expect(screen.queryByText('Connecting…')).toBeNull()
  })

  it('a transient error keeps waiting, a gone error shows the banner', () => {
    const { client, sockets } = makeClient()
    sockets[0].opened()
    renderPane(client)

    act(() =>
      sockets[0].deliver(
        '{"type":"session:error","sessionId":"s1","message":"hiccup","reason":"transient"}',
      ),
    )
    expect(screen.queryByText('Session exited.')).toBeNull()

    act(() =>
      sockets[0].deliver('{"type":"session:error","sessionId":"s1","message":"dead","reason":"gone"}'),
    )
    expect(screen.getByText('Session exited.')).toBeTruthy()
  })

  it('shows the exited banner for a dead session without mounting', () => {
    const { client, sockets } = makeClient()
    sockets[0].opened()
    renderPane(client, 'exited')

    expect(screen.getByText('Session exited.')).toBeTruthy()
    expect(h.calls.open).not.toHaveBeenCalled()
    expect(sockets[0].sent).toEqual([])
  })

  it('shows a starting layer for a not_started session', () => {
    const { client, sockets } = makeClient()
    sockets[0].opened()
    renderPane(client, 'not_started')

    expect(screen.getByText('Starting…')).toBeTruthy()
    expect(h.calls.open).not.toHaveBeenCalled()
    expect(sockets[0].sent).toEqual([])
  })

  it('shows the offline layer when the line drops', () => {
    const { client, sockets } = makeClient()
    sockets[0].opened()
    renderPane(client)

    act(() => sockets[0].close(1006, 'drop'))
    expect(screen.getByText('Offline — reconnecting…')).toBeTruthy()
  })

  it('shows the waiting hint for waiting_for_human', () => {
    const { client, sockets } = makeClient()
    sockets[0].opened()
    renderPane(client, 'waiting_for_human')

    act(() => sockets[0].deliver('{"type":"session:opened","sessionId":"s1"}'))
    expect(screen.getByText('Waiting for your input')).toBeTruthy()
  })

  it('caps the scrollback at 10000 lines and opts into proposed APIs', () => {
    const { client, sockets } = makeClient()
    sockets[0].opened()
    renderPane(client)

    expect(h.calls.lastOptions?.scrollback).toBe(10000)
    expect(h.calls.lastOptions?.allowProposedApi).toBe(true)
  })

  it('closes the session and disposes the terminal on unmount', () => {
    const { client, sockets } = makeClient()
    sockets[0].opened()
    const view = renderPane(client)

    view.unmount()

    expect(sockets[0].sent.at(-1)).toBe('{"type":"session:close","sessionId":"s1"}')
    expect(h.calls.dispose).toHaveBeenCalledOnce()
    expect(h.calls.onDataDispose).toHaveBeenCalledOnce()
    expect(h.calls.onResizeDispose).toHaveBeenCalledOnce()
  })
})
