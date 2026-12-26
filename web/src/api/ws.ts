export type ServerMessage = { type: string } & Record<string, unknown>

export interface WsEvents {
  onOpen?: () => void
  onMessage: (message: ServerMessage) => void
  onClose?: (code: number, reason: string) => void
}

export interface WsClientOptions {
  heartbeatMs?: number
  baseDelayMs?: number
  maxDelayMs?: number
  random?: () => number
}

// The written contract for "a socket". The real browser WebSocket satisfies
// it at runtime; the test fake implements it. This interface is the seam.
export interface WsLike {
  readyState: number
  send(data: string): void
  close(code?: number, reason?: string): void
  onopen: (() => void) | null
  onmessage: ((event: { data: string }) => void) | null
  onclose: ((event: { code: number; reason: string }) => void) | null
}

export const DEFAULT_HEARTBEAT_MS = 20_000
export const DEFAULT_BASE_DELAY_MS = 1_000
export const DEFAULT_MAX_DELAY_MS = 30_000

// The reconnect delay for attempt N: exponential with a cap, then jittered
// by a factor in [0.5, 1.5) so many tabs never redial in lockstep. Pure, so
// the tests can pin exact values by injecting a fixed random.
export function nextDelay(
  attempt: number,
  baseDelayMs: number,
  maxDelayMs: number,
  random: () => number = Math.random,
): number {
  const raw = Math.min(baseDelayMs * 2 ** attempt, maxDelayMs)
  return Math.round(raw * (0.5 + random()))
}

// The browser's phone operator: opens the line to /ws, keeps it alive with
// heartbeats, redials with backoff and jitter when it drops, and hands every
// checked message to one callback.
export class WsClient {
  private socket: WsLike | null = null
  private attempts = 0
  private stopped = false
  private heartbeatTimer: ReturnType<typeof setInterval> | null = null
  private reconnectTimer: ReturnType<typeof setTimeout> | null = null
  private lastSeenAt = 0
  private readonly url: string
  private readonly events: WsEvents
  private readonly options: Required<WsClientOptions>
  private readonly socketFactory: (url: string) => WsLike

  constructor(
    url: string,
    events: WsEvents,
    options: WsClientOptions = {},
    socketFactory: (url: string) => WsLike = (url) => new WebSocket(url) as unknown as WsLike,
  ) {
    this.url = url
    this.events = events
    this.options = {
      heartbeatMs: DEFAULT_HEARTBEAT_MS,
      baseDelayMs: DEFAULT_BASE_DELAY_MS,
      maxDelayMs: DEFAULT_MAX_DELAY_MS,
      random: Math.random,
      ...options,
    }
    this.socketFactory = socketFactory
  }

  start(): void {
    if (this.socket) return
    this.stopped = false
    this.connect()
  }

  // The final word: no timers, no socket, and the stopped flag makes any
  // late onclose refuse to redial.
  stop(): void {
    this.stopped = true
    this.clearReconnect()
    this.stopHeartbeat()
    this.socket?.close(1000, 'client stopped')
    this.socket = null
  }

  private connect(): void {
    if (this.stopped) return
    this.socket = this.socketFactory(this.url)
    this.socket.onopen = () => {
      this.attempts = 0
      this.lastSeenAt = Date.now()
      this.startHeartbeat()
      this.events.onOpen?.()
    }
    this.socket.onmessage = (event) => {
      this.handleMessage(String(event.data))
    }
    this.socket.onclose = (event) => {
      this.socket = null
      this.stopHeartbeat()
      this.events.onClose?.(event.code, event.reason)
      if (this.stopped) return
      this.scheduleReconnect()
    }
  }

  private handleMessage(text: string): void {
    // Any bytes prove the line is alive — refresh the watchdog clock even
    // before parsing: the watchdog guards the wire, not the vocabulary.
    this.lastSeenAt = Date.now()
    let data: unknown
    try {
      data = JSON.parse(text)
    } catch {
      return
    }
    if (typeof data !== 'object' || data === null) return
    const message = data as ServerMessage
    if (typeof message.type !== 'string' || message.type === '') return
    this.events.onMessage(message)
  }

  private scheduleReconnect(): void {
    this.clearReconnect()
    const delay = nextDelay(this.attempts, this.options.baseDelayMs, this.options.maxDelayMs, this.options.random)
    this.attempts += 1
    this.reconnectTimer = setTimeout(() => {
      this.reconnectTimer = null
      this.connect()
    }, delay)
  }

  private clearReconnect(): void {
    if (this.reconnectTimer !== null) {
      clearTimeout(this.reconnectTimer)
      this.reconnectTimer = null
    }
  }

  private startHeartbeat(): void {
    this.stopHeartbeat()
    this.heartbeatTimer = setInterval(() => {
      this.socket?.send(JSON.stringify({ type: 'ping' }))
      if (Date.now() - this.lastSeenAt > this.options.heartbeatMs * 2) {
        this.socket?.close(1001, 'heartbeat timeout')
      }
    }, this.options.heartbeatMs)
  }

  private stopHeartbeat(): void {
    if (this.heartbeatTimer !== null) {
      clearInterval(this.heartbeatTimer)
      this.heartbeatTimer = null
    }
  }
}
