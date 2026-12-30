// Shapes that mirror the CURRENT daemon's JSON (camelCase wire format), as
// served today. This is the pre-migration model: projects/worktrees/sessions
// with the tmux-era fields, plus modes and doctor. No chat events, permissions
// or git status yet — those arrive in later phases.
export type SessionState =
  | 'not_started'
  | 'working'
  | 'idle'
  | 'waiting_for_human'
  | 'done'
  | 'exited'

export interface Project {
  id: string
  name: string
  path: string
  prefix: string
  isGit: boolean
  defaultBranch?: string
  createdAt: string
  hidden: boolean
}

export interface Worktree {
  id: string
  projectId: string
  name?: string
  branch: string
  branchIsPlaceholder: boolean
  baseBranch?: string
  baseSha?: string
  createdAt: string
  sortOrder: number
}

export interface Session {
  id: string
  worktreeId?: string
  projectId: string
  sortOrder: number
  type: 'agent'
  modeId?: string
  name?: string
  nameSource?: 'auto' | 'user'
  state: SessionState
  reason?: string
  lastTransitionAt: string
  modelOverride?: string
  pinnedAt?: string
  initialPrompt?: string
  archivedAt?: string
}

export type DoctorStatus = 'ok' | 'error' | 'timeout'

export interface DoctorCheck {
  name: string
  status: DoctorStatus
  detail: string
  installHint?: string
}

export interface DoctorReport {
  hostname: string
  hostOs: string
  checks: DoctorCheck[]
}

export interface HealthInfo {
  ok: boolean
  version: string
  port: number
  uptime: number
}
