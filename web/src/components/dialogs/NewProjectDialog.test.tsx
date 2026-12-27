import { beforeEach, describe, expect, it, vi } from 'vitest'
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { NewProjectDialog } from './NewProjectDialog'
import { ApiError } from '../../api/errors'

vi.mock('../../api/client', () => ({
  createProject: vi.fn(),
}))

import { createProject } from '../../api/client'

function renderDialog(onCreated = vi.fn()) {
  return {
    onCreated,
    ...render(<NewProjectDialog open onClose={vi.fn()} onCreated={onCreated} />),
  }
}

describe('NewProjectDialog', () => {
  beforeEach(() => {
    vi.mocked(createProject).mockReset()
  })

  it('renders the three fields with the path focused', async () => {
    renderDialog()
    expect(screen.getByLabelText('Path')).toBeInTheDocument()
    expect(screen.getByLabelText('Name (optional)')).toBeInTheDocument()
    expect(screen.getByLabelText('Prefix (optional)')).toBeInTheDocument()
    await waitFor(() => expect(screen.getByLabelText('Path')).toHaveFocus())
  })

  it('refuses an empty path', () => {
    renderDialog()
    fireEvent.submit(screen.getByRole('form', { name: 'New project' }))
    expect(screen.getByText('Path is required.')).toBeInTheDocument()
    expect(createProject).not.toHaveBeenCalled()
  })

  it('sends only the path when name and prefix are empty', async () => {
    const user = userEvent.setup()
    renderDialog()
    await user.type(screen.getByLabelText('Path'), '/tmp/demo')
    fireEvent.submit(screen.getByRole('form', { name: 'New project' }))
    await waitFor(() => expect(createProject).toHaveBeenCalledWith({ path: '/tmp/demo' }))
  })

  it('sends the trimmed path, name, and prefix when all are filled', async () => {
    const user = userEvent.setup()
    renderDialog()
    await user.type(screen.getByLabelText('Path'), '  /tmp/demo  ')
    await user.type(screen.getByLabelText('Name (optional)'), '  My App ')
    await user.type(screen.getByLabelText('Prefix (optional)'), ' app ')
    fireEvent.submit(screen.getByRole('form', { name: 'New project' }))
    await waitFor(() =>
      expect(createProject).toHaveBeenCalledWith({ path: '/tmp/demo', name: 'My App', prefix: 'app' }),
    )
  })

  it('calls onCreated after a successful create', async () => {
    const user = userEvent.setup()
    vi.mocked(createProject).mockResolvedValue({
      id: 'demo',
      name: 'demo',
      path: '/tmp/demo',
      prefix: 'demo',
      isGit: false,
      createdAt: '2026-01-01T00:00:00Z',
      hidden: false,
    })
    const { onCreated } = renderDialog()
    await user.type(screen.getByLabelText('Path'), '/tmp/demo')
    fireEvent.submit(screen.getByRole('form', { name: 'New project' }))
    await waitFor(() => expect(onCreated).toHaveBeenCalledTimes(1))
  })

  it('shows the daemon detail when the create fails', async () => {
    const user = userEvent.setup()
    vi.mocked(createProject).mockRejectedValueOnce(
      new ApiError('bad request', 400, 'Path does not exist or is not accessible.'),
    )
    renderDialog()
    await user.type(screen.getByLabelText('Path'), '/nope')
    fireEvent.submit(screen.getByRole('form', { name: 'New project' }))
    expect(await screen.findByText('Path does not exist or is not accessible.')).toBeInTheDocument()
  })

  it('falls back to a generic message when the daemon gives no detail', async () => {
    const user = userEvent.setup()
    vi.mocked(createProject).mockRejectedValueOnce(new ApiError('gone', 500, null))
    renderDialog()
    await user.type(screen.getByLabelText('Path'), '/tmp/demo')
    fireEvent.submit(screen.getByRole('form', { name: 'New project' }))
    expect(await screen.findByText('Could not create the project. Is the daemon running?')).toBeInTheDocument()
  })
})
