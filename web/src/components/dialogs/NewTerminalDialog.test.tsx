import { beforeEach, describe, expect, it, vi } from 'vitest'
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { NewTerminalDialog } from './NewTerminalDialog'
import { ApiError } from '../../api/errors'

vi.mock('../../api/client', () => ({
  createSession: vi.fn(),
}))

import { createSession } from '../../api/client'

function renderDialog(worktreeId = 'w1', onCreated = vi.fn()) {
  return {
    onCreated,
    ...render(<NewTerminalDialog open worktreeId={worktreeId} onClose={vi.fn()} onCreated={onCreated} />),
  }
}

describe('NewTerminalDialog', () => {
  beforeEach(() => {
    vi.mocked(createSession).mockReset()
  })

  it('renders the name field focused', async () => {
    renderDialog()
    await waitFor(() => expect(screen.getByLabelText('Name (optional)')).toHaveFocus())
  })

  it('sends the worktree, type, and trimmed name', async () => {
    const user = userEvent.setup()
    renderDialog()
    await user.type(screen.getByLabelText('Name (optional)'), '  deploy ')
    fireEvent.submit(screen.getByRole('form', { name: 'New terminal' }))
    await waitFor(() =>
      expect(createSession).toHaveBeenCalledWith({ worktreeId: 'w1', type: 'terminal', name: 'deploy' }),
    )
  })

  it('omits the name when left empty', async () => {
    renderDialog()
    fireEvent.submit(screen.getByRole('form', { name: 'New terminal' }))
    await waitFor(() => expect(createSession).toHaveBeenCalledWith({ worktreeId: 'w1', type: 'terminal' }))
  })

  it('calls onCreated after a successful spawn', async () => {
    vi.mocked(createSession).mockResolvedValue({
      id: 's1',
      projectId: 'p1',
      isMain: false,
      sortOrder: 0,
      type: 'terminal',
      tmuxName: 'orqa-s1',
      useTmux: true,
      state: 'not_started',
      lastTransitionAt: '2026-01-01T00:00:00Z',
    })
    const { onCreated } = renderDialog()
    fireEvent.submit(screen.getByRole('form', { name: 'New terminal' }))
    await waitFor(() => expect(onCreated).toHaveBeenCalledTimes(1))
  })

  it('shows the daemon detail when the spawn fails', async () => {
    vi.mocked(createSession).mockRejectedValueOnce(
      new ApiError('not found', 404, 'Worktree not found.'),
    )
    renderDialog()
    fireEvent.submit(screen.getByRole('form', { name: 'New terminal' }))
    expect(await screen.findByText('Worktree not found.')).toBeInTheDocument()
  })
})
