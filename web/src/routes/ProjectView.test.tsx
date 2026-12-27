import { beforeEach, describe, expect, it, vi } from 'vitest'
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { ProjectView } from './ProjectView'
import { useServerStore } from '../store/store'
import { ApiError } from '../api/errors'
import type { Project, Session, Worktree } from '../api/types'

vi.mock('../api/client', () => ({
  deleteProject: vi.fn(),
  setProjectHidden: vi.fn(),
  createWorktree: vi.fn(),
  renameWorktree: vi.fn(),
  doneWorktree: vi.fn(),
  deleteWorktree: vi.fn(),
  createSession: vi.fn(),
  listProjects: vi.fn().mockResolvedValue([]),
  listWorktrees: vi.fn().mockResolvedValue([]),
  listSessions: vi.fn().mockResolvedValue([]),
}))

import { createSession, createWorktree, deleteProject, deleteWorktree, doneWorktree, renameWorktree, setProjectHidden } from '../api/client'

const project: Project = {
  id: 'p1',
  name: 'demo',
  path: '/tmp/demo',
  prefix: 'demo',
  isGit: true,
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
  tmuxName: 'orqa-s1',
  useTmux: true,
  state: 'not_started',
  lastTransitionAt: '2026-01-01T00:00:00Z',
}

function renderProject() {
  return render(
    <MemoryRouter initialEntries={['/project/p1']}>
      <Routes>
        <Route path="/project/:projectId" element={<ProjectView />} />
        <Route path="/" element={<div>home</div>} />
      </Routes>
    </MemoryRouter>,
  )
}

describe('ProjectView delete project', () => {
  beforeEach(() => {
    useServerStore.setState({ projects: [project], worktrees: [], sessions: [], loading: false, error: null })
    vi.mocked(deleteProject).mockReset()
    vi.mocked(deleteProject).mockResolvedValue({ removed: 'p1' })
    vi.mocked(setProjectHidden).mockReset().mockResolvedValue(project)
  })

  it('renders the project and offers a delete button', () => {
    renderProject()
    expect(screen.getByText('demo')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Delete project' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Hide project' })).toBeInTheDocument()
  })

  it('hides a project behind a confirm and navigates home', async () => {
    const user = userEvent.setup()
    renderProject()
    await user.click(screen.getByRole('button', { name: 'Hide project' }))
    await user.click(screen.getByRole('button', { name: 'Hide' }))
    expect(await screen.findByText('home')).toBeInTheDocument()
    expect(setProjectHidden).toHaveBeenCalledWith('p1', true)
  })

  it('asks for confirmation before deleting', async () => {
    const user = userEvent.setup()
    renderProject()
    await user.click(screen.getByRole('button', { name: 'Delete project' }))
    expect(screen.getByRole('dialog', { name: 'Delete project' })).toBeInTheDocument()
    expect(deleteProject).not.toHaveBeenCalled()
  })

  it('deletes and navigates home when confirmed', async () => {
    const user = userEvent.setup()
    renderProject()
    await user.click(screen.getByRole('button', { name: 'Delete project' }))
    await user.click(screen.getByRole('button', { name: 'Delete' }))
    expect(await screen.findByText('home')).toBeInTheDocument()
    expect(deleteProject).toHaveBeenCalledWith('p1')
  })

  it('shows the daemon detail and stays when the delete fails', async () => {
    vi.mocked(deleteProject).mockRejectedValueOnce(
      new ApiError('conflict', 409, 'Project still has worktrees.'),
    )
    const user = userEvent.setup()
    renderProject()
    await user.click(screen.getByRole('button', { name: 'Delete project' }))
    await user.click(screen.getByRole('button', { name: 'Delete' }))
    expect(await screen.findByText('Project still has worktrees.')).toBeInTheDocument()
    expect(screen.getByRole('dialog', { name: 'Delete project' })).toBeInTheDocument()
  })
})

describe('ProjectView worktree actions', () => {
  beforeEach(() => {
    useServerStore.setState({ projects: [project], worktrees: [worktree], sessions: [], loading: false, error: null })
    vi.mocked(createWorktree).mockReset().mockResolvedValue(worktree)
    vi.mocked(renameWorktree).mockReset().mockResolvedValue({ renamed: 'w1', name: 'x' })
    vi.mocked(doneWorktree).mockReset().mockResolvedValue({ ok: true, updated: 0, terminalsReleased: 0 })
    vi.mocked(deleteWorktree).mockReset().mockResolvedValue({ removed: 'w1' })
    vi.mocked(createSession).mockReset().mockResolvedValue(session)
  })

  it('offers the worktree action buttons', () => {
    renderProject()
    expect(screen.getByRole('button', { name: 'New worktree' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'New agent' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'New terminal' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Rename' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Done' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Delete worktree' })).toBeInTheDocument()
  })

  it('creates a worktree from the dialog', async () => {
    const user = userEvent.setup()
    renderProject()
    await user.click(screen.getByRole('button', { name: 'New worktree' }))
    await user.type(screen.getByLabelText('Branch (optional)'), 'demo-2')
    fireEvent.submit(screen.getByRole('form', { name: 'New worktree' }))
    await waitFor(() => expect(createWorktree).toHaveBeenCalledWith({ projectId: 'p1', branch: 'demo-2' }))
  })

  it('starts an agent from the worktree', async () => {
    const user = userEvent.setup()
    renderProject()
    await user.click(screen.getByRole('button', { name: 'New agent' }))
    await user.type(screen.getByLabelText('Prompt (optional)'), 'Fix the bug')
    fireEvent.submit(screen.getByRole('form', { name: 'New agent' }))
    await waitFor(() =>
      expect(createSession).toHaveBeenCalledWith({ worktreeId: 'w1', type: 'agent', prompt: 'Fix the bug' }),
    )
  })

  it('renames a worktree from the dialog', async () => {
    const user = userEvent.setup()
    renderProject()
    await user.click(screen.getByRole('button', { name: 'Rename' }))
    const input = screen.getByLabelText('Name')
    await user.clear(input)
    await user.type(input, 'renamed')
    fireEvent.submit(screen.getByRole('form', { name: 'Rename worktree' }))
    await waitFor(() => expect(renameWorktree).toHaveBeenCalledWith('w1', 'renamed'))
  })

  it('marks a worktree done behind a confirm dialog', async () => {
    const user = userEvent.setup()
    renderProject()
    await user.click(screen.getByRole('button', { name: 'Done' }))
    await user.click(screen.getByRole('button', { name: 'Mark done' }))
    await waitFor(() => expect(doneWorktree).toHaveBeenCalledWith('w1'))
  })

  it('deletes a worktree behind a confirm dialog', async () => {
    const user = userEvent.setup()
    renderProject()
    await user.click(screen.getByRole('button', { name: 'Delete worktree' }))
    await user.click(screen.getByRole('button', { name: 'Delete' }))
    await waitFor(() => expect(deleteWorktree).toHaveBeenCalledWith('w1'))
  })
})
