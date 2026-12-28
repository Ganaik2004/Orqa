import { beforeEach, describe, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { LeftSidebar } from './LeftSidebar'
import { useServerStore } from '../../store/store'
import type { Project, Session, Worktree } from '../../api/types'

vi.mock('../../api/client', () => ({
  listProjects: vi.fn(),
  listWorktrees: vi.fn(),
  listSessions: vi.fn(),
  createProject: vi.fn(),
  reorderWorktree: vi.fn(),
}))

import { listProjects, listSessions, listWorktrees } from '../../api/client'

const mockedProjects = vi.mocked(listProjects)
const mockedWorktrees = vi.mocked(listWorktrees)
const mockedSessions = vi.mocked(listSessions)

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
  worktreeId: 'w1',
  projectId: 'p1',
  isMain: false,
  sortOrder: 0,
  type: 'agent',
  name: 'agent-1',
  tmuxName: 'orqa-w1-1',
  useTmux: true,
  state: 'working',
  lastTransitionAt: '2026-01-01T00:00:00Z',
}

function resetStore() {
  useServerStore.setState({ projects: [], worktrees: [], sessions: [], loading: true, error: null })
}

describe('LeftSidebar', () => {
  beforeEach(() => {
    resetStore()
    mockedProjects.mockReset()
    mockedWorktrees.mockReset()
    mockedSessions.mockReset()
  })

  it('draws projects -> worktrees -> sessions from the store', async () => {
    mockedProjects.mockResolvedValue([project])
    mockedWorktrees.mockResolvedValue([worktree])
    mockedSessions.mockResolvedValue([session])
    render(
      <MemoryRouter>
        <LeftSidebar />
      </MemoryRouter>,
    )
    expect(await screen.findByText('demo')).toBeInTheDocument()
    expect(screen.getByText('demo-1')).toBeInTheDocument()
    expect(screen.getByText('agent-1')).toBeInTheDocument()
    expect(screen.getByLabelText('status: working')).toBeInTheDocument()
  })

  it('filters hidden projects and archived sessions', async () => {
    mockedProjects.mockResolvedValue([
      project,
      { ...project, id: 'p2', name: 'hidden', hidden: true },
    ])
    mockedWorktrees.mockResolvedValue([worktree])
    mockedSessions.mockResolvedValue([session, { ...session, id: 's2', archivedAt: '2026-01-02T00:00:00Z' }])
    render(
      <MemoryRouter>
        <LeftSidebar />
      </MemoryRouter>,
    )
    expect(await screen.findByText('demo')).toBeInTheDocument()
    expect(screen.queryByText('hidden')).not.toBeInTheDocument()
  })

  it('shows an error and recovers on Retry', async () => {
    mockedProjects.mockRejectedValueOnce(new TypeError('down'))
    mockedWorktrees.mockResolvedValue([])
    mockedSessions.mockResolvedValue([])
    render(
      <MemoryRouter>
        <LeftSidebar />
      </MemoryRouter>,
    )
    expect(await screen.findByText(/Cannot load the sidebar/)).toBeInTheDocument()

    mockedProjects.mockResolvedValueOnce([project])
    await userEvent.setup().click(screen.getByRole('button', { name: 'Retry' }))
    expect(await screen.findByText('demo')).toBeInTheDocument()
    expect(screen.queryByText(/Cannot load the sidebar/)).not.toBeInTheDocument()
  })

  it('shows the empty-state hint when there are no projects', async () => {
    mockedProjects.mockResolvedValue([])
    mockedWorktrees.mockResolvedValue([])
    mockedSessions.mockResolvedValue([])
    render(
      <MemoryRouter>
        <LeftSidebar />
      </MemoryRouter>,
    )
    expect(await screen.findByText(/No projects yet/)).toBeInTheDocument()
  })

  it('opens the new-project dialog from the button', async () => {
    const user = userEvent.setup()
    mockedProjects.mockResolvedValue([])
    mockedWorktrees.mockResolvedValue([])
    mockedSessions.mockResolvedValue([])
    render(
      <MemoryRouter>
        <LeftSidebar />
      </MemoryRouter>,
    )
    await user.click(screen.getByRole('button', { name: /New project/ }))
    expect(screen.getByRole('dialog', { name: 'New project' })).toBeInTheDocument()
  })
})
