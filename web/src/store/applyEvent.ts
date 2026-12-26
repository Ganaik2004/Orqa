import type { Project, Session, SessionState, Worktree } from '../api/types'
import type { ServerMessage } from '../api/ws'

// The three slices the sidebar draws. The pure reducer works on this shape,
// never on the store itself — pure in, pure out, easy to test.
export interface ServerData {
  projects: Project[]
  worktrees: Worktree[]
  sessions: Session[]
}

function upsert<T>(items: T[], item: T, idOf: (item: T) => string): T[] {
  const id = idOf(item)
  const index = items.findIndex((existing) => idOf(existing) === id)
  if (index === -1) return [...items, item]
  const replaced = [...items]
  replaced[index] = item
  return replaced
}

function removeById<T>(items: T[], id: string, idOf: (item: T) => string): T[] {
  if (!items.some((item) => idOf(item) === id)) return items
  return items.filter((item) => idOf(item) !== id)
}

// Flat messages ARE the row plus the tag; the store wants the row, not the
// tag. Strip the "type" key and return the rest, cast to the row type.
function rowFrom<T>(message: ServerMessage): T {
  const { type: _type, ...row } = message
  return row as T
}

// One event in, one honest answer out. Unknown types are ignored (forward
// compatibility, mirroring the module 3 gate); when nothing changed, the
// SAME object comes back, so the store can skip re-rendering entirely.
export function applyServerMessage(data: ServerData, message: ServerMessage): ServerData {
  switch (message.type) {
    case 'project:created':
    case 'project:updated':
      return { ...data, projects: upsert(data.projects, rowFrom<Project>(message), (p) => p.id) }

    case 'project:deleted':
      return { ...data, projects: removeById(data.projects, (message as unknown as { projectId: string }).projectId, (p) => p.id) }

    case 'worktree:created':
    case 'worktree:updated':
      return { ...data, worktrees: upsert(data.worktrees, rowFrom<Worktree>(message), (w) => w.id) }

    case 'worktree:deleted':
      return { ...data, worktrees: removeById(data.worktrees, (message as unknown as { worktreeId: string }).worktreeId, (w) => w.id) }

    case 'session:created':
    case 'session:updated': {
      // Session events nest their payload under "session" — the session wire
      // dict carries its own "type" field, which would collide with the tag.
      const event = message as unknown as { session: Session }
      return { ...data, sessions: upsert(data.sessions, event.session, (s) => s.id) }
    }

    case 'session:deleted':
      return { ...data, sessions: removeById(data.sessions, (message as unknown as { sessionId: string }).sessionId, (s) => s.id) }

    case 'session:state': {
      const event = message as unknown as { sessionId: string; state: SessionState }
      const index = data.sessions.findIndex((s) => s.id === event.sessionId)
      if (index === -1) return data
      if (data.sessions[index].state === event.state) return data
      const sessions = [...data.sessions]
      sessions[index] = { ...sessions[index], state: event.state }
      return { ...data, sessions }
    }

    default:
      return data
  }
}
