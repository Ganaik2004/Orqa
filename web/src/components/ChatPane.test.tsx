import { act, render, screen } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { ChatPane } from './ChatPane'
import { useConnStore } from '../hooks/useConnection'
import { createSessionChatState, useChatStore } from '../store/chat'
import type { AgentSession, ChatEvent } from '../lib/types'

vi.mock('../api/client', () => ({
  api: {
    listSessionEvents: vi.fn(() => new Promise(() => {})),
    sendMessage: vi.fn(() => new Promise(() => {})),
  },
}))

const baseSession: AgentSession = {
  id: 's1',
  projectId: 'p1',
  cli: 'command-code',
  status: 'idle',
  createdAt: '2026-01-01T00:00:00.000Z',
  updatedAt: '2026-01-01T00:00:00.000Z',
  lastActivityAt: '2026-01-01T00:00:00.000Z',
}

function ev(overrides: Partial<ChatEvent> = {}): ChatEvent {
  return {
    id: 'e1',
    sessionId: 's1',
    seq: 1,
    rev: 1,
    type: 'agent_message',
    content: { text: 'hi' },
    createdAt: '2026-01-01T00:00:00.000Z',
    ...overrides,
  }
}

function seed(events: ChatEvent[]) {
  const state = createSessionChatState()
  state.loaded = true
  for (const event of events) state.events[event.seq] = event
  useChatStore.setState({ bySession: { s1: state } })
}

beforeEach(() => {
  useChatStore.setState({ bySession: {} })
  useConnStore.setState({ state: 'connected' })
})

describe('ChatPane', () => {
  it('renders user, agent and system events and hides P16 and P14 event types', () => {
    seed([
      ev({ seq: 1, type: 'user_message', content: { text: 'fix the bug' } }),
      ev({ seq: 2, type: 'agent_message', content: { text: 'Working on it', streaming: false } }),
      ev({ seq: 3, type: 'tool_call', content: { title: 'Read file' } }),
      ev({ seq: 4, type: 'system', content: { text: 'Session started' } }),
      ev({ seq: 5, type: 'system', content: { modeId: 'default' } }),
      ev({ seq: 6, type: 'thinking', content: { text: 'secret thought' } }),
    ])
    render(<ChatPane session={baseSession} />)
    expect(screen.getByText('fix the bug')).toBeInTheDocument()
    expect(screen.getByText('Working on it')).toBeInTheDocument()
    expect(screen.getByText(/Session started/)).toBeInTheDocument()
    expect(screen.queryByText('Read file')).not.toBeInTheDocument()
    expect(screen.queryByText('secret thought')).not.toBeInTheDocument()
    expect(screen.getByText('Command Code')).toBeInTheDocument()
    expect(screen.getByRole('textbox', { name: 'Message the agent' })).toBeInTheDocument()
  })

  it('shows the streaming caret until the final rev replaces the message', () => {
    seed([ev({ seq: 1, type: 'agent_message', content: { text: 'Hel', streaming: true } })])
    const { container } = render(<ChatPane session={baseSession} />)
    expect(screen.getByText('Hel')).toBeInTheDocument()
    expect(screen.getByText('streaming…')).toBeInTheDocument()
    expect(container.querySelector('.ev-agent .caret')).not.toBeNull()

    act(() => {
      useChatStore.getState().applyServerEvent(
        's1',
        ev({ seq: 1, rev: 2, type: 'agent_message', content: { text: 'Hello', streaming: false } }),
      )
    })
    expect(screen.getByText('Hello')).toBeInTheDocument()
    expect(screen.queryByText('streaming…')).not.toBeInTheDocument()
    expect(container.querySelector('.ev-agent .caret')).toBeNull()
  })

  it('shows the processing indicator only while the agent is working', () => {
    seed([])
    const { rerender } = render(<ChatPane session={baseSession} />)
    expect(screen.queryByText('Agent is working…')).not.toBeInTheDocument()
    rerender(<ChatPane session={{ ...baseSession, status: 'working' }} />)
    expect(screen.getByText('Agent is working…')).toBeInTheDocument()
  })
})
