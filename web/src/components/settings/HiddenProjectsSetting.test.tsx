import { beforeEach, describe, expect, it, vi } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { HiddenProjectsSetting } from './HiddenProjectsSetting'
import { useServerStore } from '../../store/store'
import type { Project } from '../../api/types'

vi.mock('../../api/client', () => ({
  setProjectHidden: vi.fn(),
  listProjects: vi.fn().mockResolvedValue([]),
  listWorktrees: vi.fn().mockResolvedValue([]),
  listSessions: vi.fn().mockResolvedValue([]),
}))

import { setProjectHidden } from '../../api/client'

const hiddenProject: Project = {
  id: 'p1',
  name: 'hidden',
  path: '/tmp/hidden',
  prefix: 'h',
  isGit: false,
  createdAt: '2026-01-01T00:00:00Z',
  hidden: true,
}

const visibleProject: Project = { ...hiddenProject, id: 'p2', name: 'visible', hidden: false }

describe('HiddenProjectsSetting', () => {
  beforeEach(() => {
    useServerStore.setState({
      projects: [hiddenProject, visibleProject],
      worktrees: [],
      sessions: [],
      loading: false,
      error: null,
    })
    vi.mocked(setProjectHidden).mockReset().mockResolvedValue(hiddenProject)
  })

  it('lists only hidden projects', () => {
    render(<HiddenProjectsSetting />)
    expect(screen.getByText('hidden')).toBeInTheDocument()
    expect(screen.queryByText('visible')).not.toBeInTheDocument()
  })

  it('unhides a project', async () => {
    const user = userEvent.setup()
    render(<HiddenProjectsSetting />)
    await user.click(screen.getByRole('button', { name: 'Unhide' }))
    await waitFor(() => expect(setProjectHidden).toHaveBeenCalledWith('p1', false))
  })
})
