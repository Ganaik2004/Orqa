import { useState } from 'react'
import { describe, expect, it, vi } from 'vitest'
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { Dialog } from './Dialog'

describe('Dialog', () => {
  it('renders nothing while closed', () => {
    render(
      <Dialog open={false} title="Hidden" onClose={() => {}}>
        body
      </Dialog>,
    )
    expect(screen.queryByRole('dialog')).toBeNull()
  })

  it('renders the title and body with the accessible-name contract', () => {
    render(
      <Dialog open title="Create project" onClose={() => {}}>
        Some form
      </Dialog>,
    )
    const dialog = screen.getByRole('dialog', { name: 'Create project' })
    expect(dialog).toHaveAttribute('aria-modal', 'true')
    expect(screen.getByText('Some form')).toBeInTheDocument()
  })

  it('calls onClose when Escape is pressed', async () => {
    const user = userEvent.setup()
    const onClose = vi.fn()
    render(
      <Dialog open title="T" onClose={onClose}>
        body
      </Dialog>,
    )
    await user.keyboard('{Escape}')
    expect(onClose).toHaveBeenCalledTimes(1)
  })

  it('only the topmost dialog answers Escape', async () => {
    const user = userEvent.setup()
    const bottomClose = vi.fn()
    const topClose = vi.fn()
    render(
      <>
        <Dialog open title="Bottom" onClose={bottomClose}>
          bottom body
        </Dialog>
        <Dialog open title="Top" onClose={topClose}>
          top body
        </Dialog>
      </>,
    )
    await user.keyboard('{Escape}')
    expect(topClose).toHaveBeenCalledTimes(1)
    expect(bottomClose).not.toHaveBeenCalled()
  })

  it('closes on an overlay click but not on a card click', () => {
    const onClose = vi.fn()
    render(
      <Dialog open title="T" onClose={onClose}>
        body
      </Dialog>,
    )
    const overlay = document.querySelector('.dialog-overlay')
    const card = document.querySelector('.dialog-card')
    expect(overlay).not.toBeNull()
    expect(card).not.toBeNull()
    fireEvent.mouseDown(card!)
    expect(onClose).not.toHaveBeenCalled()
    fireEvent.mouseDown(overlay!)
    expect(onClose).toHaveBeenCalledTimes(1)
  })

  it('moves focus to the first input when it opens', async () => {
    render(
      <Dialog open title="T" onClose={() => {}}>
        <input placeholder="name" />
      </Dialog>,
    )
    await waitFor(() => expect(screen.getByPlaceholderText('name')).toHaveFocus())
  })

  it('prefers an explicit data-autofocus element over the first input', async () => {
    render(
      <Dialog open title="T" onClose={() => {}}>
        <input placeholder="first" />
        <button type="button" data-autofocus>
          Go
        </button>
      </Dialog>,
    )
    await waitFor(() => expect(screen.getByRole('button', { name: 'Go' })).toHaveFocus())
  })

  it('restores focus to the trigger element when it closes', async () => {
    const user = userEvent.setup()
    function Harness() {
      const [open, setOpen] = useState(false)
      return (
        <>
          <button type="button" onClick={() => setOpen(true)}>
            trigger
          </button>
          <Dialog open={open} title="T" onClose={() => setOpen(false)}>
            body
          </Dialog>
        </>
      )
    }
    render(<Harness />)
    const trigger = screen.getByRole('button', { name: 'trigger' })
    trigger.focus()
    await user.click(trigger)
    expect(screen.getByRole('dialog')).toBeInTheDocument()
    await user.keyboard('{Escape}')
    await waitFor(() => expect(trigger).toHaveFocus())
  })

  it('wraps Shift+Tab from the first control to the last', async () => {
    render(
      <Dialog
        open
        title="T"
        onClose={() => {}}
        footer={
          <>
            <button type="button">Cancel</button>
            <button type="button">OK</button>
          </>
        }
      >
        <input placeholder="name" />
      </Dialog>,
    )
    const input = screen.getByPlaceholderText('name')
    await waitFor(() => expect(input).toHaveFocus())
    // The first focusable in DOM order is the close button, not the input.
    const close = screen.getByRole('button', { name: 'Close dialog' })
    close.focus()
    fireEvent.keyDown(document, { key: 'Tab', shiftKey: true })
    expect(screen.getByRole('button', { name: 'OK' })).toHaveFocus()
  })

  it('wraps Tab from the last control back to the first', async () => {
    render(
      <Dialog
        open
        title="T"
        onClose={() => {}}
        footer={
          <>
            <button type="button">Cancel</button>
            <button type="button">OK</button>
          </>
        }
      >
        <input placeholder="name" />
      </Dialog>,
    )
    const ok = screen.getByRole('button', { name: 'OK' })
    ok.focus()
    fireEvent.keyDown(document, { key: 'Tab' })
    expect(screen.getByRole('button', { name: 'Close dialog' })).toHaveFocus()
  })
})
