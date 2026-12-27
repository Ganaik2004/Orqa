import { afterEach, describe, expect, it, vi } from 'vitest'
import { nextDelay, WsClient } from './ws'
import type { ServerMessage, WsLike } from './ws'

class FakeSocket implements WsLike {
  readyState = 1
  sent: string[] = []
  closedCode: number | null = null
  readonly url: string
  onopen: (() => void) | null = null
  onmessage: ((event: { data: string }) => void) | null = null
  onclose: ((event: { code: number; reason: string }) => void) | null = null

  constructor(url: string) {
    this.url = url
  }

  send(data: string): void {
    this.sent.push(data)
  }

  close(code = 1000, reason = ''): void {
    this.closedCode = code
    this.onclose?.({ code, reason })
  }

  // Test helpers — the fake plays the network.
  opened(): void {
    this.onopen?.()
  }

  deliver(text: string): void {
    this.onmessage?.({ data: text })
  }
}

// Every client gets deterministic timing: heartbeat every 1000 ms, backoff
// 1000/2000/4000 capped at 8000, and a fixed random of 0.5 so the jitter
// factor is exactly 1.0 and every delay is an exact, assertable number.
function makeClient(onMessage: (message: ServerMessage) => void, sockets: FakeSocket[]): WsClient {
  const factory = (url: string): FakeSocket => {
    const socket = new FakeSocket(url)
    sockets.push(socket)
    return socket
  }
  return new WsClient(
    '/ws',
    { onMessage },
    { heartbeatMs: 1000, baseDelayMs: 1000, maxDelayMs: 8000, random: () => 0.5 },
    factory,
  )
}

afterEach(() => {
  vi.useRealTimers()
})

describe('WsClient', () => {
  it('dispatches a parsed message to onMessage', () => {
    const seen: ServerMessage[] = []
    const sockets: FakeSocket[] = []
    const client = makeClient((message) => seen.push(message), sockets)

    client.start()
    const socket = sockets[0]
    socket.opened()
    socket.deliver('{"type":"session:state","sessionId":"s1","state":"working"}')

    expect(seen).toEqual([{ type: 'session:state', sessionId: 's1', state: 'working' }])
  })

  it('ignores non-JSON text and messages without a string type', () => {
    const seen: ServerMessage[] = []
    const sockets: FakeSocket[] = []
    const client = makeClient((message) => seen.push(message), sockets)

    client.start()
    const socket = sockets[0]
    socket.opened()
    socket.deliver('not json')
    socket.deliver('{"type": 42}')

    expect(seen).toEqual([])
  })

  it('reconnects with a growing delay after a drop', () => {
    vi.useFakeTimers()
    const sockets: FakeSocket[] = []
    const client = makeClient(() => {}, sockets)

    client.start()
    sockets[0].opened()
    sockets[0].close(1006, 'network')

    // First retry: attempt 0 -> 1000 ms. 999 ms is not enough, 1 more is.
    vi.advanceTimersByTime(999)
    expect(sockets).toHaveLength(1)
    vi.advanceTimersByTime(1)
    expect(sockets).toHaveLength(2)

    // Second retry: attempt 1 -> 2000 ms.
    sockets[1].close(1006, 'network again')
    vi.advanceTimersByTime(1999)
    expect(sockets).toHaveLength(2)
    vi.advanceTimersByTime(1)
    expect(sockets).toHaveLength(3)
  })

  it('resets the backoff after a successful open', () => {
    vi.useFakeTimers()
    const sockets: FakeSocket[] = []
    const client = makeClient(() => {}, sockets)

    client.start()
    sockets[0].opened()
    sockets[0].close(1006, 'drop')

    vi.advanceTimersByTime(1000)
    expect(sockets).toHaveLength(2)

    // A successful open erases the failure memory: the next drop waits the
    // base delay again, not the doubled one.
    sockets[1].opened()
    sockets[1].close(1006, 'drop again')
    vi.advanceTimersByTime(1000)
    expect(sockets).toHaveLength(3)
  })

  it('stop closes the line and prevents reconnects', () => {
    vi.useFakeTimers()
    const sockets: FakeSocket[] = []
    const client = makeClient(() => {}, sockets)

    client.start()
    sockets[0].opened()
    client.stop()

    vi.advanceTimersByTime(60_000)
    expect(sockets).toHaveLength(1)
  })

  it('sends a ping every heartbeat interval', () => {
    vi.useFakeTimers()
    const sockets: FakeSocket[] = []
    const client = makeClient(() => {}, sockets)

    client.start()
    const socket = sockets[0]
    socket.opened()

    vi.advanceTimersByTime(1000)
    expect(socket.sent).toEqual(['{"type":"ping"}'])
    vi.advanceTimersByTime(1000)
    expect(socket.sent).toEqual(['{"type":"ping"}', '{"type":"ping"}'])
  })

  it('a pong keeps the line alive; silence closes it', () => {
    vi.useFakeTimers()
    const sockets: FakeSocket[] = []
    const client = makeClient(() => {}, sockets)

    client.start()
    const socket = sockets[0]
    socket.opened()

    // Traffic at 1500 ms refreshes the watchdog clock.
    vi.advanceTimersByTime(1500)
    socket.deliver('{"type":"pong"}')
    vi.advanceTimersByTime(1000)
    expect(socket.closedCode).toBeNull()

    // No traffic after that: at 4000 ms the silence is 2500 ms, more than
    // the two-interval limit, and the watchdog kills the line itself.
    vi.advanceTimersByTime(1500)
    expect(socket.closedCode).toBe(1001)
  })

  it('exposes the current status for late subscribers', () => {
    const sockets: FakeSocket[] = []
    const client = makeClient(() => {}, sockets)
    expect(client.status).toBe('connecting')

    client.start()
    sockets[0].opened()
    expect(client.status).toBe('online')

    sockets[0].close(1006, 'drop')
    expect(client.status).toBe('offline')
    client.stop()
  })

  it('reports connection transitions to status listeners', () => {
    const statuses: string[] = []
    const sockets: FakeSocket[] = []
    const client = makeClient(() => {}, sockets)
    client.onStatus((status) => statuses.push(status))

    client.start()
    sockets[0].opened()
    sockets[0].close(1006, 'drop')

    expect(statuses).toEqual(['online', 'offline'])
    client.stop()
  })

  it('fires onOpen when the line comes up', () => {
    let opened = 0
    const sockets: FakeSocket[] = []
    const factory = (url: string): FakeSocket => {
      const socket = new FakeSocket(url)
      sockets.push(socket)
      return socket
    }
    const client = new WsClient(
      '/ws',
      { onOpen: () => { opened += 1 }, onMessage: () => {} },
      { heartbeatMs: 1000, baseDelayMs: 1000, maxDelayMs: 8000, random: () => 0.5 },
      factory,
    )

    client.start()
    sockets[0].opened()

    expect(opened).toBe(1)
    client.stop()
  })

  it('reports the close code through onClose', () => {
    const closes: Array<{ code: number; reason: string }> = []
    const sockets: FakeSocket[] = []
    const factory = (url: string): FakeSocket => {
      const socket = new FakeSocket(url)
      sockets.push(socket)
      return socket
    }
    const client = new WsClient(
      '/ws',
      {
        onMessage: () => {},
        onClose: (code, reason) => closes.push({ code, reason }),
      },
      { heartbeatMs: 1000, baseDelayMs: 1000, maxDelayMs: 8000, random: () => 0.5 },
      factory,
    )

    client.start()
    sockets[0].opened()
    sockets[0].close(4401, 'Session expired or revoked')

    expect(closes).toEqual([{ code: 4401, reason: 'Session expired or revoked' }])
    client.stop()
  })
})

describe('terminal messages', () => {
  it('sendSessionOpen sends the session id and size', () => {
    const sockets: FakeSocket[] = []
    const client = makeClient(() => {}, sockets)
    client.start()
    sockets[0].opened()

    client.sendSessionOpen('s1', 120, 30)

    expect(sockets[0].sent).toEqual([
      '{"type":"session:open","sessionId":"s1","cols":120,"rows":30}',
    ])
  })

  it('sendSessionInput sends the keystrokes verbatim', () => {
    const sockets: FakeSocket[] = []
    const client = makeClient(() => {}, sockets)
    client.start()
    sockets[0].opened()

    client.sendSessionInput('s1', 'echo hi\n')

    expect(sockets[0].sent).toEqual([
      '{"type":"session:input","sessionId":"s1","data":"echo hi\\n"}',
    ])
  })

  it('sendSessionResize sends the new size', () => {
    const sockets: FakeSocket[] = []
    const client = makeClient(() => {}, sockets)
    client.start()
    sockets[0].opened()

    client.sendSessionResize('s1', 140, 35)

    expect(sockets[0].sent).toEqual([
      '{"type":"session:resize","sessionId":"s1","cols":140,"rows":35}',
    ])
  })

  it('sendSessionClose sends only the session id', () => {
    const sockets: FakeSocket[] = []
    const client = makeClient(() => {}, sockets)
    client.start()
    sockets[0].opened()

    client.sendSessionClose('s1')

    expect(sockets[0].sent).toEqual(['{"type":"session:close","sessionId":"s1"}'])
  })

  it('a typed listener hears its message and can unsubscribe', () => {
    const seen: ServerMessage[] = []
    const sockets: FakeSocket[] = []
    const client = makeClient(() => {}, sockets)
    const off = client.on('session:output', (message) => seen.push(message))
    client.start()
    const socket = sockets[0]
    socket.opened()

    socket.deliver('{"type":"session:output","sessionId":"s1","chunk":"hi"}')
    expect(seen).toEqual([{ type: 'session:output', sessionId: 's1', chunk: 'hi' }])

    off()
    socket.deliver('{"type":"session:output","sessionId":"s1","chunk":"again"}')
    expect(seen).toHaveLength(1)
  })

  it('sending while the line is down drops the message silently', () => {
    const sockets: FakeSocket[] = []
    const client = makeClient(() => {}, sockets)

    // No start(): the socket is null, the page must not crash.
    expect(() => client.sendSessionInput('s1', 'x')).not.toThrow()
    expect(() => client.sendSessionClose('s1')).not.toThrow()
    expect(sockets).toHaveLength(0)
  })
})

describe('nextDelay', () => {
  it('grows exponentially and caps at the maximum', () => {
    const fixed = (): number => 0.5
    expect(nextDelay(0, 1000, 8000, fixed)).toBe(1000)
    expect(nextDelay(1, 1000, 8000, fixed)).toBe(2000)
    expect(nextDelay(2, 1000, 8000, fixed)).toBe(4000)
    expect(nextDelay(3, 1000, 8000, fixed)).toBe(8000)
    expect(nextDelay(10, 1000, 8000, fixed)).toBe(8000)
  })
})
