import { create } from 'zustand'
import { listProjects, listSessions, listWorktrees } from '../api/client'
import type { Project, Session, Worktree } from '../api/types'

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
}))
