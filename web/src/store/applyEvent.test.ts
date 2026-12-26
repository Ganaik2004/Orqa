// @vitest-environment node
import { describe, expect, it } from 'vitest'
import { applyServerMessage } from './applyEvent'
import { useServerStore } from './store'
import type { Project, Session, Worktree } from '../api/types'
import type { ServerData } from './applyEvent'

const project: Project = {
  id: 'p1', name: 'demo', path: '/tmp/demo', prefix: 'demo',
  isGit: false, createdAt: '2026-01-01T00:00:00Z', hidden: false,
}
const worktree: Worktree = {
  id: 'w1', projectId: 'p1', branch: 'demo-1', branchIsPlaceholder: false,
  createdAt: '2026-01-01T00:00:00Z', sortOrder: 0,
}
const session: Session = {
  id: 's1', projectId: 'p1', isMain: false, sortOrder: 0, type: 'terminal',
  tmuxName: 'orqa-s1', useTmux: true, state: 'working', lastTransitionAt: '2026-01-01T00:00:00Z',
}

function empty(): ServerData {
  return { projects: [], worktrees: [], sessions: [] }
}

describe('applyServerMessage', () => {
  it('project:created appends an unknown project', () => {
    const next = applyServerMessage(empty(), { type: 'project:created', ...project })
    expect(next.projects).toEqual([project])
  })

  it('project:created replaces an existing project (idempotent double-apply)', () => {
    const data: ServerData = { ...empty(), projects: [{ ...project, name: 'old' }] }
    const next = applyServerMessage(data, { type: 'project:created', ...project })
    expect(next.projects).toHaveLength(1)
    expect(next.projects[0].name).toBe('demo')
  })

  it('project:updated replaces by id', () => {
    const data: ServerData = { ...empty(), projects: [project] }
    const next = applyServerMessage(data, { type: 'project:updated', ...project, name: 'renamed' })
    expect(next.projects[0].name).toBe('renamed')
  })

  it('project:deleted removes by id and ignores a stranger', () => {
    const data: ServerData = { ...empty(), projects: [project] }
    expect(applyServerMessage(data, { type: 'project:deleted', projectId: 'nope' }).projects).toHaveLength(1)
    expect(applyServerMessage(data, { type: 'project:deleted', projectId: 'p1' }).projects).toHaveLength(0)
  })

  it('worktree:created and worktree:deleted round-trip', () => {
    const created = applyServerMessage(empty(), { type: 'worktree:created', ...worktree })
    expect(created.worktrees).toEqual([worktree])
    expect(applyServerMessage(created, { type: 'worktree:deleted', worktreeId: 'w1' }).worktrees).toEqual([])
  })

  it('session:created appends and session:deleted removes', () => {
    const created = applyServerMessage(empty(), { type: 'session:created', session })
    expect(created.sessions).toEqual([session])
    expect(applyServerMessage(created, { type: 'session:deleted', sessionId: 's1' }).sessions).toEqual([])
  })

  it('session:state updates only the state field', () => {
    const data: ServerData = { ...empty(), sessions: [session] }
    const next = applyServerMessage(data, { type: 'session:state', sessionId: 's1', state: 'waiting_for_human' })
    expect(next.sessions[0].state).toBe('waiting_for_human')
    expect(next.sessions[0].tmuxName).toBe('orqa-s1')
  })

  it('session:state for a stranger or the same state changes nothing', () => {
    const data: ServerData = { ...empty(), sessions: [session] }
    expect(applyServerMessage(data, { type: 'session:state', sessionId: 'nope', state: 'exited' })).toBe(data)
    expect(applyServerMessage(data, { type: 'session:state', sessionId: 's1', state: 'working' })).toBe(data)
  })

  it('unknown message types are ignored', () => {
    const data: ServerData = { ...empty(), projects: [project] }
    expect(applyServerMessage(data, { type: 'mode:created', name: 'x' })).toBe(data)
  })
})

describe('useServerStore.applyEvent', () => {
  it('writes an event into the store slices', () => {
    useServerStore.setState({ projects: [], worktrees: [], sessions: [session], loading: false, error: null })
    useServerStore.getState().applyEvent({ type: 'session:state', sessionId: 's1', state: 'exited' })
    expect(useServerStore.getState().sessions[0].state).toBe('exited')
  })
})
