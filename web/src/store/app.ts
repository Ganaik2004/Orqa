// App store — hydrated from the real daemon. No mock data: this is the live
// model the backend serves today (projects, worktrees, sessions, doctor).
import { create } from 'zustand'
import { api } from '../api/client'
import type { DoctorCheck, Project, Session, Worktree } from '../lib/types'

interface AppState {
  loaded: boolean
  projects: Project[]
  worktrees: Worktree[]
  sessions: Session[]
  doctor: DoctorCheck[]
  hydrate: () => Promise<void>
}

export const useApp = create<AppState>((set) => ({
  loaded: false,
  projects: [],
  worktrees: [],
  sessions: [],
  doctor: [],
  hydrate: async () => {
    const [projects, worktrees, sessions, report] = await Promise.all([
      api.listProjects(),
      api.listWorktrees(),
      api.listSessions(),
      api.getDoctor().catch(() => ({ checks: [] })),
    ])
    set({ projects, worktrees, sessions, doctor: report.checks, loaded: true })
  },
}))

// Join helpers used by the screens to walk worktree -> project and vice versa.
export function worktreesOf(worktrees: Worktree[], projectId: string): Worktree[] {
  return worktrees.filter((w) => w.projectId === projectId)
}

export function sessionOf(sessions: Session[], worktreeId: string): Session | undefined {
  return sessions.find((s) => s.worktreeId === worktreeId)
}
