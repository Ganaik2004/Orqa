import { describe, expect, it, vi } from 'vitest'
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { RenameDialog } from './RenameDialog'

function renderDialog(onSave = vi.fn()) {
  return {
    onSave,
    ...render(
      <RenameDialog
        open
        title="Rename worktree"
        label="Name"
        initialName="old-name"
        busy={false}
        error={null}
        onSave={onSave}
        onCancel={vi.fn()}
      />,
    ),
  }
}

describe('RenameDialog', () => {
  it('starts with the current name focused', async () => {
    renderDialog()
    expect(screen.getByLabelText('Name')).toHaveValue('old-name')
    await waitFor(() => expect(screen.getByLabelText('Name')).toHaveFocus())
  })

  it('refuses an empty name', () => {
    const { onSave } = renderDialog()
    fireEvent.change(screen.getByLabelText('Name'), { target: { value: '   ' } })
    fireEvent.submit(screen.getByRole('form', { name: 'Rename worktree' }))
    expect(screen.getByText('Name is required.')).toBeInTheDocument()
    expect(onSave).not.toHaveBeenCalled()
  })

  it('saves the trimmed name', async () => {
    const user = userEvent.setup()
    const { onSave } = renderDialog()
    const input = screen.getByLabelText('Name')
    await user.clear(input)
    await user.type(input, '  new-name  ')
    fireEvent.submit(screen.getByRole('form', { name: 'Rename worktree' }))
    expect(onSave).toHaveBeenCalledWith('new-name')
  })

  it('shows the error passed down from the parent', () => {
    render(
      <RenameDialog
        open
        title="Rename worktree"
        label="Name"
        initialName="old-name"
        busy={false}
        error="That name already exists."
        onSave={vi.fn()}
        onCancel={vi.fn()}
      />,
    )
    expect(screen.getByText('That name already exists.')).toBeInTheDocument()
  })
})
