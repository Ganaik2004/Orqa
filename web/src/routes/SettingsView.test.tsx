import { beforeEach, describe, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { SettingsView } from './SettingsView'
import { useThemeStore } from '../store/theme'
import { useServerStore } from '../store/store'

vi.mock('../api/client', () => ({
  getHealth: vi.fn().mockResolvedValue({ ok: true, version: '0.0.1', port: 7421, uptime: 0 }),
  getDoctor: vi.fn().mockResolvedValue({
    hostname: 'box',
    hostOs: 'Linux',
    checks: [{ name: 'git', status: 'ok', detail: 'git version' }],
  }),
  setProjectHidden: vi.fn(),
  listProjects: vi.fn().mockResolvedValue([]),
  listWorktrees: vi.fn().mockResolvedValue([]),
  listSessions: vi.fn().mockResolvedValue([]),
}))

describe('SettingsView', () => {
  beforeEach(() => {
    localStorage.clear()
    useThemeStore.setState({ theme: 'dark' })
    useServerStore.setState({ projects: [], worktrees: [], sessions: [], loading: false, error: null })
  })

  it('shows the five sections with appearance active by default', () => {
    render(<SettingsView />)
    expect(screen.getByRole('button', { name: 'Appearance' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Hidden projects' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Storage' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'About' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Doctor' })).toBeInTheDocument()
    expect(screen.getByRole('radio', { name: 'Dark' })).toBeInTheDocument()
  })

  it('switches to the storage section', async () => {
    const user = userEvent.setup()
    render(<SettingsView />)
    await user.click(screen.getByRole('button', { name: 'Storage' }))
    expect(screen.getByText(/orqa keeps its data/)).toBeInTheDocument()
  })

  it('switches to the about section and shows the version', async () => {
    const user = userEvent.setup()
    render(<SettingsView />)
    await user.click(screen.getByRole('button', { name: 'About' }))
    expect(await screen.findByText('0.0.1')).toBeInTheDocument()
  })

  it('switches to the doctor section and shows a check', async () => {
    const user = userEvent.setup()
    render(<SettingsView />)
    await user.click(screen.getByRole('button', { name: 'Doctor' }))
    expect(await screen.findByText('git')).toBeInTheDocument()
  })
})
