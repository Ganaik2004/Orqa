import { beforeEach, describe, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { ProjectView } from './ProjectView'
import { useServerStore } from '../store/store'
import { ApiError } from '../api/errors'
import type { Project } from '../api/types'

vi.mock('../api/client', () => ({
  deleteProject: vi.fn(),
  listProjects: vi.fn().mockResolvedValue([]),
  listWorktrees: vi.fn().mockResolvedValue([]),
  listSessions: vi.fn().mockResolvedValue([]),
}))

import { deleteProject } from '../api/client'

const project: Project = {
  id: 'p1',
  name: 'demo',
  path: '/tmp/demo',
  prefix: 'demo',
  isGit: false,
  createdAt: '2026-01-01T00:00:00Z',
  hidden: false,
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

describe('ProjectView delete', () => {
  beforeEach(() => {
    useServerStore.setState({ projects: [project], worktrees: [], sessions: [], loading: false, error: null })
    vi.mocked(deleteProject).mockReset()
    vi.mocked(deleteProject).mockResolvedValue({ removed: 'p1' })
  })

  it('renders the project and offers a delete button', () => {
    renderProject()
    expect(screen.getByText('demo')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Delete project' })).toBeInTheDocument()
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
