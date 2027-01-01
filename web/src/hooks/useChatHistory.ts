// Loads a session's chat history from REST first, then the live WS events
// (routed by useConnection) merge into the same store by seq + rev.
import { useCallback, useEffect, useRef, useState } from 'react'
import { api } from '../api/client'
import type { ChatEvent } from '../lib/types'
import { sortedEvents, useChatStore } from '../store/chat'
import { useConnStore } from './useConnection'

export const EVENTS_PAGE_SIZE = 200
const MAX_PAGES = 50

/** Read forward from afterSeq until the server returns a short page. */
async function fetchEventsFrom(sessionId: string, afterSeq: number): Promise<ChatEvent[]> {
  const events: ChatEvent[] = []
  let cursor = afterSeq
  for (let page = 0; page < MAX_PAGES; page += 1) {
    const batch = await api.listSessionEvents(sessionId, cursor, EVENTS_PAGE_SIZE)
    events.push(...batch)
    if (batch.length < EVENTS_PAGE_SIZE) break
    cursor = batch[batch.length - 1].seq
  }
  return events
}

export function useChatHistory(sessionId: string | null): { retry: () => void } {
  const [attempt, setAttempt] = useState(0)
  const conn = useConnStore((s) => s.state)
  const wasDown = useRef(false)

  useEffect(() => {
    if (!sessionId) return
    let cancelled = false
    const load = async () => {
      useChatStore.getState().beginHistory(sessionId)
      try {
        const events = await fetchEventsFrom(sessionId, 0)
        if (!cancelled) useChatStore.getState().receiveHistory(sessionId, events)
      } catch (e) {
        if (!cancelled) useChatStore.getState().failHistory(sessionId, (e as Error).message)
      }
    }
    void load()
    return () => {
      cancelled = true
    }
  }, [sessionId, attempt])

  // After a reconnect, fetch only what arrived while we were disconnected.
  useEffect(() => {
    if (!sessionId) return
    if (conn === 'reconnecting' || conn === 'disconnected') {
      wasDown.current = true
      return
    }
    if (conn !== 'connected' || !wasDown.current) return
    wasDown.current = false
    const state = useChatStore.getState().bySession[sessionId]
    if (!state?.loaded) return
    const lastSeq = sortedEvents(state).at(-1)?.seq ?? 0
    let cancelled = false
    void (async () => {
      try {
        const events = await fetchEventsFrom(sessionId, lastSeq)
        if (!cancelled) useChatStore.getState().receiveHistory(sessionId, events)
      } catch {
        /* keep what we have; live events still merge */
      }
    })()
    return () => {
      cancelled = true
    }
  }, [conn, sessionId])

  const retry = useCallback(() => setAttempt((n) => n + 1), [])
  return { retry }
}
