import { describe, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import App from './App'

vi.mock('./api/client', () => ({
  checkAuthStatus: vi.fn(),
  listProjects: vi.fn().mockResolvedValue([]),
  listWorktrees: vi.fn().mockResolvedValue([]),
  listSessions: vi.fn().mockResolvedValue([]),
}))

import { checkAuthStatus } from './api/client'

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
})
