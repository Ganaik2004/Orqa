// Shapes that mirror the daemon's JSON (camelCase wire format), as served now.
// Kept in sync with src/orqa/types.py. No chat events, permissions or git
// status yet (backend doesn't provide them); those screens stay disabled.
export type AgentStatus =
  | 'not_started'
  | 'working'
  | 'idle'
  | 'waiting_for_human'
  | 'done'
  | 'exited'

export interface Project {
  id: string
  name: string
  repoPath: string
  prefix: string
  defaultBranch?: string
  createdAt: string
  hidden: boolean
}

export interface Worktree {
  id: string
  projectId: string
  name?: string
  branch: string
  baseBranch?: string
  path: string
  status: 'active' | 'done'
  createdAt: string
}

export interface AgentSession {
  id: string
  worktreeId?: string
  projectId: string
  name?: string
  cli: string
  status: AgentStatus
  acpSessionId?: string
  pid?: number
  rulesSource?: string
  exitReason?: string
  createdAt: string
  updatedAt: string
  lastActivityAt: string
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