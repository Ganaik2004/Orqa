import { ApiError } from './errors'
import type { DoctorReport, Mode, OnboardingStatus, Project, Session, Worktree } from './types'

// P6's gate: every browser write (non-GET) must carry this header, or the
// daemon answers 403 before the route runs. GETs are exempt (safe methods).
const CSRF_HEADER = 'x-orqa-csrf'

interface RequestOptions {
  method?: 'GET' | 'POST' | 'PATCH' | 'DELETE'
  body?: unknown
}

// The single door for all daemon calls. Paths are relative on purpose:
// the page and the API share one origin (the Vite proxy), so we address
// the door, never the machine or the port. When P17 makes the daemon serve
// the built app, this file changes zero lines.
async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const headers: Record<string, string> = {}
  if (options.method && options.method !== 'GET') {
    headers[CSRF_HEADER] = '1'
  }
  let body: string | undefined
  if (options.body !== undefined) {
    headers['Content-Type'] = 'application/json'
    body = JSON.stringify(options.body)
  }
  const response = await fetch(path, {
    method: options.method ?? 'GET',
    headers,
    body,
    credentials: 'same-origin',
  })
  if (!response.ok) {
    // The daemon answers failures as {"detail": "human explanation"}. Read
    // it so callers can show the real reason (e.g. "Path does not exist")
    // instead of a generic "request failed". A non-JSON or detail-less body
    // is fine — detail stays null.
    let detail: string | null = null
    try {
      const body = (await response.json()) as { detail?: unknown }
      detail = typeof body.detail === 'string' ? body.detail : null
    } catch {
      detail = null
    }
    throw new ApiError(`Request to ${path} failed`, response.status, detail)
  }
  return (await response.json()) as T
}

export type AuthCheckResult = 'authed' | 'unauthenticated' | 'unreachable'

// Three outcomes, decided here so callers never parse status codes:
// 200 -> authed; a 401 from the daemon -> unauthenticated; anything else
// (daemon down, proxy down, network) -> unreachable. Mirrors the
// reference's AuthCheckResult.
export async function checkAuthStatus(): Promise<AuthCheckResult> {
  try {
    await request('/api/auth/check')
    return 'authed'
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) {
      return 'unauthenticated'
    }
    return 'unreachable'
  }
}

// Exchanges the one-time code from `orqa auth login` for the signed
// orqa-session cookie. A wrong or used code arrives as a 401 ApiError.
export async function browserLogin(code: string): Promise<void> {
  await request('/api/auth/browser', { method: 'POST', body: { code } })
}

// Clears the cookie (the daemon answers Set-Cookie with max-age 0).
export async function logout(): Promise<void> {
  await request('/api/auth/logout', { method: 'POST' })
}

export async function listProjects(): Promise<Project[]> {
  return request<Project[]>('/api/projects')
}

export async function listWorktrees(): Promise<Worktree[]> {
  return request<Worktree[]>('/api/worktrees')
}

export async function listSessions(): Promise<Session[]> {
  return request<Session[]>('/api/sessions')
}

export interface NewProjectInput {
  path: string
  name?: string
  prefix?: string
}

// Mutations: POST creates, DELETE removes. Both routes already existed in
// P5; the browser is only now learning to press them.
export async function createProject(input: NewProjectInput): Promise<Project> {
  return request<Project>('/api/projects', { method: 'POST', body: input })
}

export async function deleteProject(projectId: string): Promise<{ removed: string }> {
  return request<{ removed: string }>(`/api/projects/${projectId}`, { method: 'DELETE' })
}

// One route serves both hide and unhide: the `hidden` flag is the only
// change, so a single PATCH with a boolean is the honest shape.
export async function setProjectHidden(projectId: string, hidden: boolean): Promise<Project> {
  return request<Project>(`/api/projects/${projectId}`, { method: 'PATCH', body: { hidden } })
}

export interface HealthInfo {
  ok: boolean
  version: string
  port: number
  uptime: number
}

// /health is auth-exempt and not under /api — it is the one daemon fact the
// browser can read without a session. The About section uses it.
export async function getHealth(): Promise<HealthInfo> {
  return request<HealthInfo>('/health')
}

// The doctor report: which tools the machine has, and how to fix the missing
// ones. Auth-gated like every /api route.
export async function getDoctor(): Promise<DoctorReport> {
  return request<DoctorReport>('/api/doctor')
}

// Onboarding is a machine fact, so the flag lives in the daemon's config.json
// — every browser on this machine agrees about it.
export async function getOnboardingDone(): Promise<OnboardingStatus> {
  return request<OnboardingStatus>('/api/config/onboarding')
}

export async function setOnboardingDone(): Promise<OnboardingStatus> {
  return request<OnboardingStatus>('/api/config/onboarding', { method: 'POST' })
}

export interface NewWorktreeInput {
  projectId: string
  name?: string
  branch?: string
  prompt?: string
}

export async function createWorktree(input: NewWorktreeInput): Promise<Worktree> {
  return request<Worktree>('/api/worktrees', { method: 'POST', body: input })
}

export async function renameWorktree(
  worktreeId: string,
  name: string,
): Promise<{ renamed: string; name: string }> {
  return request<{ renamed: string; name: string }>(`/api/worktrees/${worktreeId}/rename`, {
    method: 'POST',
    body: { name },
  })
}

export async function doneWorktree(
  worktreeId: string,
): Promise<{ ok: boolean; updated: number; terminalsReleased: number }> {
  return request<{ ok: boolean; updated: number; terminalsReleased: number }>(
    `/api/worktrees/${worktreeId}/done`,
    { method: 'POST' },
  )
}

export async function deleteWorktree(worktreeId: string): Promise<{ removed: string }> {
  return request<{ removed: string }>(`/api/worktrees/${worktreeId}`, { method: 'DELETE' })
}

export async function reorderWorktree(
  worktreeId: string,
  sortOrder: number,
): Promise<{ reordered: string; sortOrder: number }> {
  return request<{ reordered: string; sortOrder: number }>(`/api/worktrees/${worktreeId}/reorder`, {
    method: 'POST',
    body: { sortOrder },
  })
}

export interface NewSessionInput {
  worktreeId: string
  type: 'agent' | 'terminal'
  prompt?: string
  name?: string
}

// One endpoint spawns both kinds of session — the `type` field chooses which.
export async function createSession(input: NewSessionInput): Promise<Session> {
  return request<Session>('/api/sessions', { method: 'POST', body: input })
}

export async function renameSession(
  sessionId: string,
  name: string,
): Promise<{ renamed: string; name: string }> {
  return request<{ renamed: string; name: string }>(`/api/sessions/${sessionId}/rename`, {
    method: 'POST',
    body: { name },
  })
}

export async function terminateSession(sessionId: string): Promise<{ survived: boolean }> {
  return request<{ survived: boolean }>(`/api/sessions/${sessionId}/terminate`, { method: 'POST' })
}

export async function reorderSession(
  sessionId: string,
  sortOrder: number,
): Promise<{ reordered: string; sortOrder: number }> {
  return request<{ reordered: string; sortOrder: number }>(`/api/sessions/${sessionId}/reorder`, {
    method: 'POST',
    body: { sortOrder },
  })
}

export interface ModeInput {
  name: string
  cli: string
  context: string
  model?: string
}

export async function listModes(): Promise<Mode[]> {
  return request<Mode[]>('/api/modes')
}

export async function addMode(input: ModeInput): Promise<Mode> {
  return request<Mode>('/api/modes', { method: 'POST', body: input })
}

export async function editMode(modeId: string, input: ModeInput): Promise<Mode> {
  return request<Mode>(`/api/modes/${modeId}`, { method: 'POST', body: input })
}

export async function resetMode(modeId: string): Promise<Mode> {
  return request<Mode>(`/api/modes/${modeId}/reset`, { method: 'POST' })
}

export async function deleteMode(modeId: string): Promise<{ removed: string }> {
  return request<{ removed: string }>(`/api/modes/${modeId}`, { method: 'DELETE' })
}
