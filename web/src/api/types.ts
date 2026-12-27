// TypeScript shapes that mirror the daemon's JSON (camelCase wire format).
// The daemon drops fields that are null (exclude_none), so optional fields
// are marked with `?` and every read must handle their absence.

export type SessionState =
  | 'not_started'
  | 'working'
  | 'idle'
  | 'waiting_for_human'
  | 'done'
  | 'exited'

export type SessionType = 'agent' | 'terminal'

export interface Mode {
  id: string
  name: string
  cli: string
  context: string
  createdAt: string
  model?: string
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

export interface OnboardingStatus {
  done: boolean
}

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
  pinnedAt?: string
  hiddenAt?: string
  sortOrder: number
}

export interface Session {
  id: string
  worktreeId?: string
  projectId: string
  isMain: boolean
  sortOrder: number
  type: SessionType
  modeId?: string
  name?: string
  tmuxName: string
  useTmux: boolean
  channel?: string
  state: SessionState
  reason?: string
  lastTransitionAt: string
  initialPrompt?: string
  archivedAt?: string
}
