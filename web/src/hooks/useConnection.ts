import { useCallback, useEffect, useRef } from 'react'
import { create } from 'zustand'
import { useApp } from '../store/app'
import { useChatStore } from '../store/chat'
import type { ChatEvent } from '../lib/types'

export type ConnState = 'connecting' | 'connected' | 'reconnecting' | 'disconnected'

export const useConnStore = create<{ state: ConnState }>(() => ({ state: 'connecting' }))

// Opens the daemon WebSocket, tracks real connection state, and re-hydrates
// the app store whenever the daemon broadcasts a change. Reconnects with
// backoff. The daemon authenticates via the session cookie, so no token is
// needed in the browser.
export function useConnection(enabled = true): ConnState {
  const hydrate = useApp((s) => s.hydrate)
  const state = useConnStore((s) => s.state)
  const setState = useCallback((next: ConnState) => useConnStore.setState({ state: next }), [])
  const wsRef = useRef<WebSocket | null>(null)
  const reconnectTimer = useRef<number | null>(null)
  const attempt = useRef(0)
  const stopped = useRef(false)

  const connect = useCallback(() => {
    if (stopped.current || !enabled) return
    setState(attempt.current === 0 ? 'connecting' : 'reconnecting')
    let ws: WebSocket
    try {
      const proto = window.location.protocol === 'https:' ? 'wss' : 'ws'
      ws = new WebSocket(`${proto}://${window.location.host}/ws`)
    } catch {
      scheduleReconnect()
      return
    }
    wsRef.current = ws

    ws.onopen = () => {
      attempt.current = 0
      setState('connected')
      void hydrate()
      // subscribe to all sessions is not needed; daemon broadcasts globally
      ws.send(JSON.stringify({ type: 'ping' }))
    }

    ws.onmessage = (ev) => {
      try {
        const msg = JSON.parse(ev.data) as { type?: string; event?: ChatEvent }
        if (msg.type === 'chat:event' && msg.event) {
          useChatStore.getState().applyServerEvent(msg.event.sessionId, msg.event)
          return
        }
        if (msg.type && (msg.type.includes('updated') || msg.type.includes('created') || msg.type.includes('deleted'))) {
          void hydrate()
        }
        if (msg.type === 'pong') return
      } catch {
        /* ignore malformed frames */
      }
    }

    ws.onclose = (ev) => {
      wsRef.current = null
      if (stopped.current) return
      setState('disconnected')
      // 4401 = auth expired/revoked: don't hammer the daemon; wait for re-login.
      if (ev.code === 4401) return
      scheduleReconnect()
    }

    ws.onerror = () => {
      try {
        ws.close()
      } catch {
        /* ignore */
      }
    }

    function scheduleReconnect() {
      if (stopped.current) return
      const delay = Math.min(1000 * 2 ** attempt.current, 15000)
      attempt.current += 1
      if (reconnectTimer.current) window.clearTimeout(reconnectTimer.current)
      reconnectTimer.current = window.setTimeout(connect, delay)
    }
  }, [hydrate, setState])

  useEffect(() => {
    if (!enabled) {
      setState('disconnected')
      return
    }
    stopped.current = false
    connect()
    // keepalive ping
    const ping = window.setInterval(() => {
      const ws = wsRef.current
      if (ws && ws.readyState === WebSocket.OPEN) {
        ws.send(JSON.stringify({ type: 'ping' }))
      }
    }, 20000)
    return () => {
      stopped.current = true
      if (reconnectTimer.current) window.clearTimeout(reconnectTimer.current)
      window.clearInterval(ping)
      try {
        wsRef.current?.close()
      } catch {
        /* ignore */
      }
    }
  }, [connect, enabled])

  return state
}