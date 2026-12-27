import { beforeEach, describe, expect, it, vi } from 'vitest'
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { SessionView } from './SessionView'
import { useServerStore } from '../store/store'
import { ApiError } from '../api/errors'
import type { Session } from '../api/types'

vi.mock('../api/client', () => ({
  renameSession: vi.fn(),
  terminateSession: vi.fn(),
  listProjects: vi.fn().mockResolvedValue([]),
  listWorktrees: vi.fn().mockResolvedValue([]),
  listSessions: vi.fn().mockResolvedValue([]),
}))

import { renameSession, terminateSession } from '../api/client'

const session: Session = {
  id: 's1',
  worktreeId: 'w1',
  projectId: 'p1',
  isMain: false,
  sortOrder: 0,
  type: 'agent',
  name: 'agent-1',
  tmuxName: 'orqa-s1',
  useTmux: true,
  state: 'working',
  lastTransitionAt: '2026-01-01T00:00:00Z',
}

function renderSession() {
  return render(
    <MemoryRouter initialEntries={['/session/s1']}>
      <Routes>
        <Route path="/session/:sessionId" element={<SessionView />} />
        <Route path="/project/:projectId" element={<div>project page</div>} />
      </Routes>
    </MemoryRouter>,
  )
}

describe('SessionView actions', () => {
  beforeEach(() => {
    useServerStore.setState({ projects: [], worktrees: [], sessions: [session], loading: false, error: null, wsClient: null })
    vi.mocked(renameSession).mockReset().mockResolvedValue({ renamed: 's1', name: 'x' })
    vi.mocked(terminateSession).mockReset().mockResolvedValue({ survived: false })
  })

  it('offers rename and terminate', () => {
    renderSession()
    expect(screen.getByRole('button', { name: 'Rename' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Terminate' })).toBeInTheDocument()
  })

  it('renames the session from the dialog', async () => {
    const user = userEvent.setup()
    renderSession()
    await user.click(screen.getByRole('button', { name: 'Rename' }))
    const input = screen.getByLabelText('Name')
    await user.clear(input)
    await user.type(input, 'renamed-agent')
    fireEvent.submit(screen.getByRole('form', { name: 'Rename session' }))
    await waitFor(() => expect(renameSession).toHaveBeenCalledWith('s1', 'renamed-agent'))
  })

  it('terminates behind a confirm and navigates to the project', async () => {
    const user = userEvent.setup()
    renderSession()
    await user.click(screen.getByRole('button', { name: 'Terminate' }))
    await user.click(screen.getByRole('button', { name: 'Terminate session' }))
    expect(await screen.findByText('project page')).toBeInTheDocument()
    expect(terminateSession).toHaveBeenCalledWith('s1')
  })

  it('shows the daemon detail when terminate is refused', async () => {
    vi.mocked(terminateSession).mockRejectedValueOnce(
      new ApiError('bad request', 400, 'Cannot terminate the main session — create another session first.'),
    )
    const user = userEvent.setup()
    renderSession()
    await user.click(screen.getByRole('button', { name: 'Terminate' }))
    await user.click(screen.getByRole('button', { name: 'Terminate session' }))
    expect(
      await screen.findByText('Cannot terminate the main session — create another session first.'),
    ).toBeInTheDocument()
    expect(screen.getByRole('dialog', { name: 'Terminate session' })).toBeInTheDocument()
  })
})
