import { create } from 'zustand'
import { listProjects, listSessions, listWorktrees } from '../api/client'
import type { Project, Session, Worktree } from '../api/types'
import type { ServerMessage } from '../api/ws'
import { applyServerMessage } from './applyEvent'

// The page's one source of truth — the client-side echo of the daemon rule
// "only the daemon writes state". Components READ slices of this store and
// TRIGGER `load`; nobody fetches on their own. In P8 the WebSocket will
// write into this same store, and the components will not change at all.

interface ServerState {
  projects: Project[]
  worktrees: Worktree[]
  sessions: Session[]
  loading: boolean
  error: string | null
  load: () => Promise<void>
  applyEvent: (message: ServerMessage) => void
}

export const useServerStore = create<ServerState>((set) => ({
  projects: [],
  worktrees: [],
  sessions: [],
  loading: true,
  error: null,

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
