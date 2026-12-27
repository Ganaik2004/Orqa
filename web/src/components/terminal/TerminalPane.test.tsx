import { render } from '@testing-library/react'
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
    loadAddon: vi.fn(),
    fit: vi.fn(),
    onDataHandler: null as ((data: string) => void) | null,
    onDataDispose: vi.fn(),
  }
  class FakeTerminal {
    options: Record<string, unknown> = {}
    unicode: { activeVersion: string } | undefined = { activeVersion: '6' }
    cols = 80
    rows = 24
    open = calls.open
    write = calls.write
    dispose = calls.dispose
    loadAddon = calls.loadAddon
    onData(handler: (data: string) => void) {
      calls.onDataHandler = handler
      return { dispose: calls.onDataDispose }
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
  close(): void {}
  opened(): void {
    this.onopen?.()
  }
  deliver(text: string): void {
    this.onmessage?.({ data: text })
  }
}

const clients: WsClient[] = []

function makeClient(): { client: WsClient; socket: FakeSocket } {
  let socket: FakeSocket | null = null
  const client = new WsClient('/ws', { onMessage: () => {} }, {}, () => {
    socket = new FakeSocket()
    return socket
  })
  clients.push(client)
  client.start()
  return { client, socket: socket as unknown as FakeSocket }
}

function renderPane(client: WsClient, state: SessionState = 'working') {
  return render(<TerminalPane sessionId="s1" sessionState={state} client={client} />)
}

beforeEach(() => {
  h.calls.open.mockClear()
  h.calls.write.mockClear()
  h.calls.dispose.mockClear()
  h.calls.loadAddon.mockClear()
  h.calls.fit.mockClear()
  h.calls.onDataDispose.mockClear()
  h.calls.onDataHandler = null
  // jsdom has no ResizeObserver; the component only needs observe/disconnect.
  globalThis.ResizeObserver = class {
    observe = vi.fn()
    unobserve = vi.fn()
    disconnect = vi.fn()
  }
})

afterEach(() => {
  clients.splice(0).forEach((client) => client.stop())
})

describe('TerminalPane', () => {
  it('opens the session after subscribing to output', () => {
    const { client, socket } = makeClient()
    socket.opened()
    renderPane(client)

    // The first bytes out are the open, at the terminal's own size.
    expect(socket.sent).toEqual(['{"type":"session:open","sessionId":"s1","cols":80,"rows":24}'])

    // And a chunk delivered after the open finds the listener waiting.
    socket.deliver('{"type":"session:output","sessionId":"s1","chunk":"hi"}')
    expect(h.calls.write).toHaveBeenCalledWith('hi')
  })

  it('writes chunks straight into the terminal, filtered by session', () => {
    const { client, socket } = makeClient()
    socket.opened()
    renderPane(client)

    socket.deliver('{"type":"session:output","sessionId":"other","chunk":"noise"}')
    expect(h.calls.write).not.toHaveBeenCalled()

    socket.deliver('{"type":"session:output","sessionId":"s1","chunk":"real"}')
    expect(h.calls.write).toHaveBeenCalledWith('real')
  })

  it('forwards keystrokes and filters xterm auto-responses', () => {
    const { client, socket } = makeClient()
    socket.opened()
    renderPane(client)

    const handler = h.calls.onDataHandler
    expect(handler).not.toBeNull()
    handler?.('\u001b[?1;2c') // DA1 answer: machine talk, must be dropped
    expect(socket.sent).toHaveLength(1) // only the open went out

    handler?.('n')
    expect(socket.sent.at(-1)).toBe('{"type":"session:input","sessionId":"s1","data":"n"}')
  })

  it('closes the session and disposes the terminal on unmount', () => {
    const { client, socket } = makeClient()
    socket.opened()
    const view = renderPane(client)

    view.unmount()

    expect(socket.sent.at(-1)).toBe('{"type":"session:close","sessionId":"s1"}')
    expect(h.calls.dispose).toHaveBeenCalledOnce()
    expect(h.calls.onDataDispose).toHaveBeenCalledOnce()
  })

  it('does not open for a not-attachable state', () => {
    const { client, socket } = makeClient()
    socket.opened()
    renderPane(client, 'not_started')

    expect(h.calls.open).toHaveBeenCalledOnce() // the terminal still mounts
    expect(socket.sent).toEqual([]) // but no open goes out
  })
})
