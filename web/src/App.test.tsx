import { describe, expect, it, vi } from 'vitest'
import { act, render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import App from './App'

vi.mock('./api/client', () => ({
  checkAuthStatus: vi.fn(),
  getOnboardingDone: vi.fn().mockResolvedValue({ done: true }),
  listProjects: vi.fn().mockResolvedValue([]),
  listWorktrees: vi.fn().mockResolvedValue([]),
  listSessions: vi.fn().mockResolvedValue([]),
}))

// Workspace mounts the realtime hook, whose real WsClient would try to open
// a real WebSocket inside jsdom — the fake replaces it at the seam.
vi.mock('./api/ws', () => {
  const WsClient = vi.fn()
  WsClient.mockImplementation(function (
    this: {
      url: string
      start: ReturnType<typeof vi.fn>
      stop: ReturnType<typeof vi.fn>
      events: {
        onOpen?: () => void
        onMessage: (message: { type: string } & Record<string, unknown>) => void
        onClose?: (code: number, reason: string) => void
      }
    },
    url: string,
    events: {
      onOpen?: () => void
      onMessage: (message: { type: string } & Record<string, unknown>) => void
      onClose?: (code: number, reason: string) => void
    },
  ) {
    this.url = url
    this.events = events
    this.start = vi.fn()
    this.stop = vi.fn()
  })
  return { WsClient }
})

import { checkAuthStatus } from './api/client'
import { WsClient } from './api/ws'

const mockedCheck = vi.mocked(checkAuthStatus)

function renderApp() {
  return render(
    <MemoryRouter>
      <App />
    </MemoryRouter>,
  )
}

describe('App gate', () => {
  it('shows the retrying screen when the daemon is unreachable', async () => {
    mockedCheck.mockResolvedValue('unreachable')
    renderApp()
    expect(await screen.findByTestId('daemon-unreachable')).toBeInTheDocument()
  })

  it('shows the login screen when unauthenticated', async () => {
    mockedCheck.mockResolvedValue('unauthenticated')
    renderApp()
    expect(await screen.findByPlaceholderText('one-time code')).toBeInTheDocument()
  })

  it('shows the workspace when authed', async () => {
    mockedCheck.mockResolvedValue('authed')
    renderApp()
    expect(await screen.findByText('Select a project from the sidebar.')).toBeInTheDocument()
    expect(screen.getByText('orqa')).toBeInTheDocument()
  })

  it('an expired session knocks an authed user back to login', async () => {
    mockedCheck.mockResolvedValue('authed')
    renderApp()
    expect(await screen.findByText('Select a project from the sidebar.')).toBeInTheDocument()

    const instance = vi.mocked(WsClient).mock.instances[0] as unknown as {
      events: { onClose?: (code: number, reason: string) => void }
    }
    act(() => instance.events.onClose?.(4401, 'Session expired or revoked'))

    expect(await screen.findByPlaceholderText('one-time code')).toBeInTheDocument()
  })
})
