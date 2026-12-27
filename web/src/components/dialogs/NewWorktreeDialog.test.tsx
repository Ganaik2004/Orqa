import { beforeEach, describe, expect, it, vi } from 'vitest'
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { NewWorktreeDialog } from './NewWorktreeDialog'
import { ApiError } from '../../api/errors'

vi.mock('../../api/client', () => ({
  createWorktree: vi.fn(),
}))

import { createWorktree } from '../../api/client'

function renderDialog(projectId = 'p1', onCreated = vi.fn()) {
  return {
    onCreated,
    ...render(<NewWorktreeDialog open projectId={projectId} onClose={vi.fn()} onCreated={onCreated} />),
  }
}

describe('NewWorktreeDialog', () => {
  beforeEach(() => {
    vi.mocked(createWorktree).mockReset()
  })

  it('renders the fields with the name focused', async () => {
    renderDialog()
    expect(screen.getByLabelText('Name (optional)')).toBeInTheDocument()
    expect(screen.getByLabelText('Branch (optional)')).toBeInTheDocument()
    expect(screen.getByLabelText('Prompt (optional)')).toBeInTheDocument()
    await waitFor(() => expect(screen.getByLabelText('Name (optional)')).toHaveFocus())
  })

  it('sends the project id with the trimmed optional fields', async () => {
    const user = userEvent.setup()
    renderDialog()
    await user.type(screen.getByLabelText('Name (optional)'), '  feat ')
    await user.type(screen.getByLabelText('Branch (optional)'), ' my-branch ')
    await user.type(screen.getByLabelText('Prompt (optional)'), '  Do the thing ')
    fireEvent.submit(screen.getByRole('form', { name: 'New worktree' }))
    await waitFor(() =>
      expect(createWorktree).toHaveBeenCalledWith({
        projectId: 'p1',
        name: 'feat',
        branch: 'my-branch',
        prompt: 'Do the thing',
      }),
    )
  })

  it('omits the empty optional fields', async () => {
    renderDialog()
    fireEvent.submit(screen.getByRole('form', { name: 'New worktree' }))
    await waitFor(() => expect(createWorktree).toHaveBeenCalledWith({ projectId: 'p1' }))
  })

  it('calls onCreated after a successful create', async () => {
    vi.mocked(createWorktree).mockResolvedValue({
      id: 'w1',
      projectId: 'p1',
      branch: 'demo-1',
      branchIsPlaceholder: false,
      createdAt: '2026-01-01T00:00:00Z',
      sortOrder: 0,
    })
    const { onCreated } = renderDialog()
    fireEvent.submit(screen.getByRole('form', { name: 'New worktree' }))
    await waitFor(() => expect(onCreated).toHaveBeenCalledTimes(1))
  })

  it('shows the daemon detail when the create fails', async () => {
    vi.mocked(createWorktree).mockRejectedValueOnce(
      new ApiError('conflict', 409, "This project isn't a git repository."),
    )
    renderDialog()
    fireEvent.submit(screen.getByRole('form', { name: 'New worktree' }))
    expect(await screen.findByText("This project isn't a git repository.")).toBeInTheDocument()
  })
})
