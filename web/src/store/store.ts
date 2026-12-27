import { create } from 'zustand'
import { listProjects, listSessions, listWorktrees } from '../api/client'
import type { Project, Session, Worktree } from '../api/types'
import type { ServerMessage, WsClient } from '../api/ws'
import { applyServerMessage } from './applyEvent'

// The page's one source of truth — the client-side echo of the daemon rule
// "only the daemon writes state". Components READ slices of this store and
// TRIGGER `load`; nobody fetches on their own. In P8 the WebSocket writes
// into this same store; in P9 the same one-connection-per-tab client is
// shared from here with the terminal pane.

interface ServerState {
  projects: Project[]
  worktrees: Worktree[]
  sessions: Session[]
  loading: boolean
  error: string | null
  // The tab's single WebSocket client. The realtime hook installs it on
  // mount and clears it on unmount; the terminal pane reads it.
  wsClient: WsClient | null
  load: () => Promise<void>
  applyEvent: (message: ServerMessage) => void
  setWsClient: (client: WsClient | null) => void
}

export const useServerStore = create<ServerState>((set) => ({
  projects: [],
  worktrees: [],
  sessions: [],
  loading: true,
  error: null,
  wsClient: null,

  setWsClient: (client) => set({ wsClient: client }),

  load: async () => {
    set({ loading: true, error: null })
    try {
      const [projects, worktrees, sessions] = await Promise.all([
        listProjects(),
        listWorktrees(),
        listSessions(),
      ])
      set({ projects, worktrees, sessions, loading: false })
    } catch {
      set({ error: 'Cannot load the sidebar. Is the daemon running?', loading: false })
    }
  },

  // The socket's write-path into the store: one event, one honest change.
  // When the event changes nothing, applyServerMessage returns the same
  // slices and no component re-renders.
  applyEvent: (message) => {
    set((state) => {
      const next = applyServerMessage(state, message)
      if (next === state) return {}
      return { projects: next.projects, worktrees: next.worktrees, sessions: next.sessions }
    })
  },
}))
