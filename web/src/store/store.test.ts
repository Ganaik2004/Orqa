// @vitest-environment node
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { useServerStore } from './store'
import type { Project, Session, Worktree } from '../api/types'

vi.mock('../api/client', () => ({
  listProjects: vi.fn(),
  listWorktrees: vi.fn(),
  listSessions: vi.fn(),
}))

import { listProjects, listSessions, listWorktrees } from '../api/client'

const project: Project = {
  id: 'p1',
  name: 'demo',
  path: '/tmp/demo',
  prefix: 'demo',
  isGit: false,
  createdAt: '2026-01-01T00:00:00Z',
  hidden: false,
}
const worktree: Worktree = {
  id: 'w1',
  projectId: 'p1',
  branch: 'demo-1',
  branchIsPlaceholder: false,
  createdAt: '2026-01-01T00:00:00Z',
  sortOrder: 0,
}
const session: Session = {
  id: 's1',
  projectId: 'p1',
  isMain: false,
  sortOrder: 0,
  type: 'terminal',
  tmuxName: 'orqa-p1-1',
  useTmux: true,
  state: 'idle',
  lastTransitionAt: '2026-01-01T00:00:00Z',
}

describe('useServerStore', () => {
  beforeEach(() => {
    useServerStore.setState({ projects: [], worktrees: [], sessions: [], loading: true, error: null })
    vi.mocked(listProjects).mockReset()
    vi.mocked(listWorktrees).mockReset()
    vi.mocked(listSessions).mockReset()
  })

  it('load() fills all three slices', async () => {
    vi.mocked(listProjects).mockResolvedValue([project])
    vi.mocked(listWorktrees).mockResolvedValue([worktree])
    vi.mocked(listSessions).mockResolvedValue([session])

    await useServerStore.getState().load()

    const state = useServerStore.getState()
    expect(state.projects).toEqual([project])
    expect(state.worktrees).toEqual([worktree])
    expect(state.sessions).toEqual([session])
    expect(state.loading).toBe(false)
    expect(state.error).toBeNull()
  })

  it('load() records the failure and never leaves loading stuck', async () => {
    vi.mocked(listProjects).mockRejectedValue(new TypeError('down'))

    await useServerStore.getState().load()

    const state = useServerStore.getState()
    expect(state.error).toMatch(/Cannot load/)
    expect(state.loading).toBe(false)
  })
})
