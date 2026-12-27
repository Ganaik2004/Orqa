import { beforeEach, describe, expect, it } from 'vitest'
import { render, screen } from '@testing-library/react'
import { StorageSetting } from './StorageSetting'
import { useServerStore } from '../../store/store'
import type { Project, Session, Worktree } from '../../api/types'

const project: Project = {
  id: 'p1',
  name: 'p',
  path: '/tmp/p',
  prefix: 'p',
  isGit: false,
  createdAt: '2026-01-01T00:00:00Z',
  hidden: false,
}

const worktree: Worktree = {
  id: 'w1',
  projectId: 'p1',
  branch: 'b',
  branchIsPlaceholder: false,
  createdAt: '2026-01-01T00:00:00Z',
  sortOrder: 0,
}

const session: Session = {
  id: 's1',
  projectId: 'p1',
  isMain: false,
  sortOrder: 0,
  type: 'terminal',
  tmuxName: 't',
  useTmux: true,
  state: 'not_started',
  lastTransitionAt: '2026-01-01T00:00:00Z',
}

describe('StorageSetting', () => {
  beforeEach(() => {
    useServerStore.setState({
      projects: [project],
      worktrees: [worktree, { ...worktree, id: 'w2' }],
      sessions: [session],
      loading: false,
      error: null,
    })
  })

  it('shows the counts', () => {
    render(<StorageSetting />)
    expect(screen.getByText('2')).toBeInTheDocument()
    expect(screen.getAllByText('1')).toHaveLength(2)
  })
})
