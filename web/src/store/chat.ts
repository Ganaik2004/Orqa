// Chat store — per session, events keyed by seq, updated in place by rev.
// A row is one message or tool call: a higher rev replaces it, an equal or
// older rev is ignored. Optimistic user bubbles live beside the events until
// the daemon's own user_message event (or the failed POST) settles them.
import { create } from 'zustand'
import type { ChatEvent, LocalUserMessage } from '../lib/types'

export interface SessionChatState {
  events: Record<number, ChatEvent>
  loaded: boolean
  loading: boolean
  error: string | null
  local: LocalUserMessage[]
  sending: boolean
}

export function createSessionChatState(): SessionChatState {
  return { events: {}, loaded: false, loading: false, error: null, local: [], sending: false }
}

/** One slot per seq; a higher rev replaces the row, an equal or older rev is ignored. */
export function applyEvent(state: SessionChatState, event: ChatEvent): SessionChatState {
  const existing = state.events[event.seq]
  if (existing !== undefined && event.rev <= existing.rev) return state
  return { ...state, events: { ...state.events, [event.seq]: event } }
}

export function applyEvents(state: SessionChatState, events: ChatEvent[]): SessionChatState {
  return events.reduce((acc, event) => applyEvent(acc, event), state)
}

export function sortedEvents(state: SessionChatState): ChatEvent[] {
  return Object.values(state.events).sort((a, b) => a.seq - b.seq)
}

export function addLocalMessage(
  state: SessionChatState,
  text: string,
): { state: SessionChatState; localId: string } {
  const localId = `local-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 8)}`
  const message: LocalUserMessage = {
    localId,
    text,
    state: 'sending',
    createdAt: new Date().toISOString(),
  }
  return { state: { ...state, local: [...state.local, message], sending: true }, localId }
}

/** The POST settled: the optimistic bubble becomes sent (chip gone) or failed (Retry shown). */
export function settleLocalMessage(
  state: SessionChatState,
  localId: string,
  next: 'sent' | 'failed',
  error?: string,
): SessionChatState {
  return {
    ...state,
    sending: false,
    local: state.local.map((message) =>
      message.localId === localId
        ? { ...message, state: next, error: next === 'failed' ? error : undefined }
        : message,
    ),
  }
}

/** Retry a failed bubble: same bubble goes back to sending and the send lock returns. */
export function restartLocalMessage(state: SessionChatState, localId: string): SessionChatState {
  return {
    ...state,
    sending: true,
    local: state.local.map((message) =>
      message.localId === localId ? { ...message, state: 'sending', error: undefined } : message,
    ),
  }
}

/** Remove the oldest optimistic bubble that matches the server's user_message echo. */
export function reconcileUserMessage(state: SessionChatState, text: string): SessionChatState {
  const index = state.local.findIndex(
    (message) => message.text === text && (message.state === 'sending' || message.state === 'sent'),
  )
  if (index === -1) return state
  return { ...state, local: state.local.filter((_, i) => i !== index) }
}

function textOf(event: ChatEvent): string {
  const value = event.content.text
  return typeof value === 'string' ? value : ''
}

interface ChatStoreState {
  bySession: Record<string, SessionChatState>
  applyServerEvent: (sessionId: string, event: ChatEvent) => void
  beginHistory: (sessionId: string) => void
  receiveHistory: (sessionId: string, events: ChatEvent[]) => void
  failHistory: (sessionId: string, message: string) => void
  startLocalMessage: (sessionId: string, text: string) => string | null
  retryLocalMessage: (sessionId: string, localId: string) => boolean
  finishLocalMessage: (sessionId: string, localId: string, next: 'sent' | 'failed', error?: string) => void
}

function sessionState(state: ChatStoreState, sessionId: string): SessionChatState {
  return state.bySession[sessionId] ?? createSessionChatState()
}

export const useChatStore = create<ChatStoreState>((set, get) => ({
  bySession: {}, // keeping the server's own events, newest revision per seq

  applyServerEvent: (sessionId, event) =>
    set((state) => {
      let next = applyEvent(sessionState(state, sessionId), event)
      if (event.type === 'user_message') {
        next = reconcileUserMessage(next, textOf(event))
      }
      return { bySession: { ...state.bySession, [sessionId]: next } }
    }),

  beginHistory: (sessionId) =>
    set((state) => ({
      bySession: {
        ...state.bySession,
        [sessionId]: { ...sessionState(state, sessionId), loading: true, error: null },
      },
    })),

  receiveHistory: (sessionId, events) =>
    set((state) => {
      let next = applyEvents(sessionState(state, sessionId), events)
      for (const event of events) {
        if (event.type === 'user_message') next = reconcileUserMessage(next, textOf(event))
      }
      return {
        bySession: {
          ...state.bySession,
          [sessionId]: { ...next, loading: false, loaded: true, error: null },
        },
      }
    }),

  failHistory: (sessionId, message) =>
    set((state) => ({
      bySession: {
        ...state.bySession,
        [sessionId]: { ...sessionState(state, sessionId), loading: false, error: message },
      },
    })),

  startLocalMessage: (sessionId, text) => {
    const current = get().bySession[sessionId] ?? createSessionChatState()
    if (current.sending) return null
    const added = addLocalMessage(current, text)
    set((state) => ({ bySession: { ...state.bySession, [sessionId]: added.state } }))
    return added.localId
  },

  retryLocalMessage: (sessionId, localId) => {
    const current = get().bySession[sessionId]
    const message = current?.local.find((m) => m.localId === localId)
    if (!current || !message || message.state !== 'failed' || current.sending) return false
    set((state) => ({
      bySession: {
        ...state.bySession,
        [sessionId]: restartLocalMessage(sessionState(state, sessionId), localId),
      },
    }))
    return true
  },

  finishLocalMessage: (sessionId, localId, next, error) =>
    set((state) => ({
      bySession: {
        ...state.bySession,
        [sessionId]: settleLocalMessage(sessionState(state, sessionId), localId, next, error),
      },
    })),
}))
