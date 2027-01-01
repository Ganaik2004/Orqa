import { beforeEach, describe, expect, it, vi } from 'vitest'
import { fireEvent, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { ChatComposer } from './ChatComposer'
import { useConnStore } from '../hooks/useConnection'
import type { AgentStatus } from '../lib/types'

function setup(status: AgentStatus | null = 'idle', sending = false) {
  const onSend = vi.fn()
  render(<ChatComposer sessionStatus={status} sending={sending} onSend={onSend} />)
  return {
    onSend,
    textarea: screen.getByLabelText('Message the agent') as HTMLTextAreaElement,
    sendButton: screen.getByRole('button', { name: 'Send message' }),
  }
}

beforeEach(() => {
  useConnStore.setState({ state: 'connected' })
})

describe('ChatComposer', () => {
  it('sends on Enter, trimmed, and clears the box', async () => {
    const user = userEvent.setup()
    const { onSend, textarea } = setup()
    await user.type(textarea, '  fix the bug  {Enter}')
    expect(onSend).toHaveBeenCalledTimes(1)
    expect(onSend).toHaveBeenCalledWith('fix the bug')
    expect(textarea.value).toBe('')
  })

  it('adds a newline on Shift+Enter without sending', async () => {
    const user = userEvent.setup()
    const { onSend, textarea } = setup()
    await user.type(textarea, 'line one{Shift>}{Enter}{/Shift}line two')
    expect(onSend).not.toHaveBeenCalled()
    expect(textarea.value).toBe('line one\nline two')
  })

  it('keeps send disabled for whitespace-only input', async () => {
    const user = userEvent.setup()
    const { sendButton, textarea } = setup()
    await user.type(textarea, '   ')
    expect(sendButton).toBeDisabled()
    expect(sendButton).toHaveAttribute('title', 'Type a message first')
  })

  it('blocks a second send while the first is in flight', async () => {
    const user = userEvent.setup()
    const { onSend, textarea, sendButton } = setup('idle', true)
    await user.type(textarea, 'hello{Enter}')
    expect(onSend).not.toHaveBeenCalled()
    expect(sendButton).toBeDisabled()
  })

  it('disables the composer and explains why while disconnected', () => {
    useConnStore.setState({ state: 'reconnecting' })
    const { textarea, sendButton } = setup()
    expect(textarea).toBeDisabled()
    expect(screen.getByText('Disconnected — actions are disabled while reconnecting')).toBeInTheDocument()
    expect(sendButton).toBeDisabled()
    expect(sendButton).toHaveAttribute('title', 'Disconnected — actions are disabled while reconnecting')
  })

  it('disables the composer for a missing session', () => {
    const { textarea, sendButton } = setup(null)
    expect(textarea).toBeDisabled()
    expect(screen.getByText('No session')).toBeInTheDocument()
    expect(sendButton).toBeDisabled()
  })

  it('sends with the Send button and keeps focus in the textarea', async () => {
    const user = userEvent.setup()
    const { onSend, textarea, sendButton } = setup()
    await user.type(textarea, 'hello')
    await user.click(sendButton)
    expect(onSend).toHaveBeenCalledWith('hello')
    expect(textarea.value).toBe('')
    expect(textarea).toHaveFocus()
  })

  it('disables the composer for an exited session', () => {
    const { textarea, sendButton } = setup('exited')
    expect(textarea).toBeDisabled()
    expect(screen.getByText('Agent exited')).toBeInTheDocument()
    expect(sendButton).toBeDisabled()
  })

  it('disables the composer for a done session', () => {
    const { textarea, sendButton } = setup('done')
    expect(textarea).toBeDisabled()
    expect(screen.getByText('Session is done')).toBeInTheDocument()
    expect(sendButton).toBeDisabled()
  })

  it('keeps typing enabled but blocks send while the agent is working', async () => {
    const user = userEvent.setup()
    const { onSend, textarea, sendButton } = setup('working')
    await user.type(textarea, 'hello')
    expect(textarea).toBeEnabled()
    expect(sendButton).toBeDisabled()
    expect(screen.getByText('Agent is working — you can send when this turn ends.')).toBeInTheDocument()
    await user.type(textarea, '{Enter}')
    expect(onSend).not.toHaveBeenCalled()
  })

  it('shows the keyboard hint under the composer', () => {
    setup()
    const hint = document.querySelector('.chint')
    expect(hint?.textContent).toContain('Enter')
    expect(hint?.textContent).toContain('Shift+Enter')
  })

  it('does not send while the IME is composing', () => {
    const { onSend, textarea } = setup()
    fireEvent.change(textarea, { target: { value: 'こんにちは' } })
    fireEvent.keyDown(textarea, { key: 'Enter', isComposing: true })
    expect(onSend).not.toHaveBeenCalled()
  })
})
