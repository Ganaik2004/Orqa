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
  // The current connection state, exposed so a late subscriber can learn
  // "am I online?" without waiting for the next transition.
  private currentStatus: 'connecting' | 'online' | 'offline' = 'connecting'
  // The listening room: one set of listeners per message type. Any part of
  // the page can subscribe to one type and unsubscribe cleanly on unmount.
  private readonly listeners = new Map<string, Set<(message: ServerMessage) => void>>()
  // The status room: connection transitions, not messages. The terminal
  // pane uses it to re-open its view when a dropped line heals (P9 M10).
  private readonly statusListeners = new Set<(status: 'online' | 'offline') => void>()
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

  // Subscribe one listener to one message type. Returns an unsubscribe
  // function — the caller's cleanup drops its seat in the room.
  on(type: string, listener: (message: ServerMessage) => void): () => void {
    let set = this.listeners.get(type)
    if (!set) {
      set = new Set()
      this.listeners.set(type, set)
    }
    set.add(listener)
    return () => {
      set.delete(listener)
    }
  }

  // Subscribe to connection transitions: 'online' when a socket opens
  // (including every reconnect), 'offline' when one drops (not when the
  // client itself is stopped).
  onStatus(listener: (status: 'online' | 'offline') => void): () => void {
    this.statusListeners.add(listener)
    return () => {
      this.statusListeners.delete(listener)
    }
  }

  get status(): 'connecting' | 'online' | 'offline' {
    return this.currentStatus
  }

  private notifyStatus(status: 'online' | 'offline'): void {
    this.statusListeners.forEach((listener) => listener(status))
  }

  // The four terminal messages (P9). All four carry the session id — one
  // socket carries traffic for many kitchens.

  sendSessionOpen(sessionId: string, cols: number, rows: number): void {
    this.send({ type: 'session:open', sessionId, cols, rows })
  }

  sendSessionInput(sessionId: string, data: string): void {
    this.send({ type: 'session:input', sessionId, data })
  }

  sendSessionResize(sessionId: string, cols: number, rows: number): void {
    this.send({ type: 'session:resize', sessionId, cols, rows })
  }

  sendSessionClose(sessionId: string): void {
    this.send({ type: 'session:close', sessionId })
  }

  // The one door all four senders walk through. A message sent while the
  // line is down is dropped silently: a keystroke during a reconnect has no
  // kitchen to reach, and the page must never crash for the network's sins.
  private send(message: Record<string, unknown>): void {
    if (this.socket && this.socket.readyState === 1) {
      this.socket.send(JSON.stringify(message))
    }
  }

  private connect(): void {
    if (this.stopped) return
    this.socket = this.socketFactory(this.url)
    this.socket.onopen = () => {
      this.attempts = 0
      this.lastSeenAt = Date.now()
      this.startHeartbeat()
      this.currentStatus = 'online'
      this.events.onOpen?.()
      this.notifyStatus('online')
    }
    this.socket.onmessage = (event) => {
      this.handleMessage(String(event.data))
    }
    this.socket.onclose = (event) => {
      this.socket = null
      this.stopHeartbeat()
      this.events.onClose?.(event.code, event.reason)
      if (this.stopped) return
      this.currentStatus = 'offline'
      this.notifyStatus('offline')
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
    // The listening room hears every checked message too; each listener
    // filters for its own session id.
    this.listeners.get(message.type)?.forEach((listener) => listener(message))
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
