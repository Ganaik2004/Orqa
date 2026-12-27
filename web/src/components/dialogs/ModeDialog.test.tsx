import { beforeEach, describe, expect, it, vi } from 'vitest'
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { ModeDialog } from './ModeDialog'
import { ApiError } from '../../api/errors'
import type { Mode } from '../../api/types'

vi.mock('../../api/client', () => ({
  addMode: vi.fn(),
  editMode: vi.fn(),
}))

import { addMode, editMode } from '../../api/client'

const coding: Mode = {
  id: 'm1',
  name: 'coding',
  cli: 'command-code',
  context: 'You are a coding agent.',
  createdAt: '2026-01-01T00:00:00Z',
}

function renderNew(onSaved = vi.fn()) {
  return { onSaved, ...render(<ModeDialog open onClose={vi.fn()} onSaved={onSaved} />) }
}

describe('ModeDialog', () => {
  beforeEach(() => {
    vi.mocked(addMode).mockReset()
    vi.mocked(editMode).mockReset()
  })

  it('starts empty with the name focused for a new mode', async () => {
    renderNew()
    expect(screen.getByRole('dialog', { name: 'New mode' })).toBeInTheDocument()
    expect(screen.getByLabelText('Name')).toHaveValue('')
    expect(screen.getByLabelText('Context')).toHaveValue('')
    await waitFor(() => expect(screen.getByLabelText('Name')).toHaveFocus())
  })

  it('prefills the fields for an edit', () => {
    render(<ModeDialog open mode={coding} onClose={vi.fn()} onSaved={vi.fn()} />)
    expect(screen.getByRole('dialog', { name: 'Edit mode' })).toBeInTheDocument()
    expect(screen.getByLabelText('Name')).toHaveValue('coding')
    expect(screen.getByLabelText('Context')).toHaveValue('You are a coding agent.')
  })

  it('requires a name and a context', () => {
    renderNew()
    fireEvent.submit(screen.getByRole('form', { name: 'New mode' }))
    expect(screen.getByText('Name is required.')).toBeInTheDocument()
    expect(addMode).not.toHaveBeenCalled()
  })

  it('adds a new mode with the fixed cli', async () => {
    const user = userEvent.setup()
    renderNew()
    await user.type(screen.getByLabelText('Name'), '  reviewer ')
    await user.type(screen.getByLabelText('Context'), '  Review code. ')
    await user.type(screen.getByLabelText('Model (optional)'), ' model-x ')
    fireEvent.submit(screen.getByRole('form', { name: 'New mode' }))
    await waitFor(() =>
      expect(addMode).toHaveBeenCalledWith({
        name: 'reviewer',
        cli: 'command-code',
        context: 'Review code.',
        model: 'model-x',
      }),
    )
  })

  it('edits an existing mode', async () => {
    const user = userEvent.setup()
    render(<ModeDialog open mode={coding} onClose={vi.fn()} onSaved={vi.fn()} />)
    const name = screen.getByLabelText('Name')
    await user.clear(name)
    await user.type(name, 'reviewer')
    fireEvent.submit(screen.getByRole('form', { name: 'Edit mode' }))
    await waitFor(() =>
      expect(editMode).toHaveBeenCalledWith('m1', {
        name: 'reviewer',
        cli: 'command-code',
        context: 'You are a coding agent.',
      }),
    )
  })

  it('shows the daemon detail on failure', async () => {
    vi.mocked(addMode).mockRejectedValueOnce(
      new ApiError('bad request', 400, "A mode named 'coding' already exists."),
    )
    const user = userEvent.setup()
    renderNew()
    await user.type(screen.getByLabelText('Name'), 'coding')
    await user.type(screen.getByLabelText('Context'), 'x')
    fireEvent.submit(screen.getByRole('form', { name: 'New mode' }))
    expect(await screen.findByText("A mode named 'coding' already exists.")).toBeInTheDocument()
  })
})
