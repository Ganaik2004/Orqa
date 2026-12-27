import { beforeEach, describe, expect, it, vi } from 'vitest'
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { NewAgentDialog } from './NewAgentDialog'
import { ApiError } from '../../api/errors'

vi.mock('../../api/client', () => ({
  createSession: vi.fn(),
}))

import { createSession } from '../../api/client'

function renderDialog(worktreeId = 'w1', onCreated = vi.fn()) {
  return {
    onCreated,
    ...render(<NewAgentDialog open worktreeId={worktreeId} onClose={vi.fn()} onCreated={onCreated} />),
  }
}

describe('NewAgentDialog', () => {
  beforeEach(() => {
    vi.mocked(createSession).mockReset()
  })

  it('renders the fields with the prompt focused', async () => {
    renderDialog()
    expect(screen.getByLabelText('Prompt (optional)')).toBeInTheDocument()
    expect(screen.getByLabelText('Name (optional)')).toBeInTheDocument()
    await waitFor(() => expect(screen.getByLabelText('Prompt (optional)')).toHaveFocus())
  })

  it('sends the worktree, type, and trimmed fields', async () => {
    const user = userEvent.setup()
    renderDialog()
    await user.type(screen.getByLabelText('Prompt (optional)'), '  Fix the bug ')
    await user.type(screen.getByLabelText('Name (optional)'), ' bug-fix ')
    fireEvent.submit(screen.getByRole('form', { name: 'New agent' }))
    await waitFor(() =>
      expect(createSession).toHaveBeenCalledWith({
        worktreeId: 'w1',
        type: 'agent',
        prompt: 'Fix the bug',
        name: 'bug-fix',
      }),
    )
  })

  it('omits the empty optional fields', async () => {
    renderDialog()
    fireEvent.submit(screen.getByRole('form', { name: 'New agent' }))
    await waitFor(() => expect(createSession).toHaveBeenCalledWith({ worktreeId: 'w1', type: 'agent' }))
  })

  it('calls onCreated after a successful spawn', async () => {
    vi.mocked(createSession).mockResolvedValue({
      id: 's1',
      projectId: 'p1',
      isMain: false,
      sortOrder: 0,
      type: 'agent',
      tmuxName: 'orqa-s1',
      useTmux: true,
      state: 'not_started',
      lastTransitionAt: '2026-01-01T00:00:00Z',
    })
    const { onCreated } = renderDialog()
    fireEvent.submit(screen.getByRole('form', { name: 'New agent' }))
    await waitFor(() => expect(onCreated).toHaveBeenCalledTimes(1))
  })

  it('shows the daemon detail when the spawn fails', async () => {
    vi.mocked(createSession).mockRejectedValueOnce(
      new ApiError('not found', 404, 'Worktree not found.'),
    )
    renderDialog()
    fireEvent.submit(screen.getByRole('form', { name: 'New agent' }))
    expect(await screen.findByText('Worktree not found.')).toBeInTheDocument()
  })
})
