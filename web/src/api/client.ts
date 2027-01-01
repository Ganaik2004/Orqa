// The single door to the daemon. Paths are relative on purpose: the page and
// the API share one origin (the Vite proxy), so we address the door, never the
// machine or the port. Non-GET requests carry the P6 CSRF header.
import type { AgentSession, ChatEvent, DoctorReport, HealthInfo, Project, Worktree } from '../lib/types'

const CSRF_HEADER = 'x-orqa-csrf'

interface RequestOptions {
  method?: 'GET' | 'POST' | 'PATCH' | 'DELETE'
  body?: unknown
}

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
    let detail: string | null = null
    try {
      const data = (await response.json()) as { detail?: unknown }
      detail = typeof data.detail === 'string' ? data.detail : null
    } catch {
      detail = null
    }
    const error = new Error(detail ?? `Request to ${path} failed (${response.status})`) as Error & {
      status: number
      detail: string | null
    }
    error.status = response.status
    error.detail = detail
    throw error
  }
  return (await response.json()) as T
}

export type AuthCheckResult = 'authed' | 'unauthenticated' | 'unreachable'

export async function checkAuthStatus(): Promise<AuthCheckResult> {
  try {
    await request('/api/auth/check')
    return 'authed'
  } catch (error) {
    const status = (error as { status?: number }).status
    return status === 401 ? 'unauthenticated' : 'unreachable'
  }
}

export async function browserLogin(code: string): Promise<void> {
  await request('/api/auth/browser', { method: 'POST', body: { code } })
}

export const api = {
  listProjects: () => request<Project[]>('/api/projects'),
  createProject: (input: { path: string; name?: string; prefix?: string }) =>
    request<Project>('/api/projects', { method: 'POST', body: input }),
  removeProject: (id: string) =>
    request<{ removed: string }>(`/api/projects/${id}`, { method: 'DELETE' }),

  listWorktrees: (project?: string) =>
    request<Worktree[]>(`/api/worktrees${project ? `?project=${project}` : ''}`),
  createWorktree: (input: { projectId: string; name?: string; base?: string; branch?: string; prompt?: string }) =>
    request<Worktree>('/api/worktrees', { method: 'POST', body: input }),
  removeWorktree: (id: string, purge = false) =>
    request<{ removed: string }>(`/api/worktrees/${id}${purge ? '?purge=true' : ''}`, { method: 'DELETE' }),
  markWorktreeDone: (id: string) =>
    request<{ ok: boolean; updated: number }>(`/api/worktrees/${id}/done`, { method: 'POST' }),

  listSessions: (project?: string) =>
    request<AgentSession[]>(`/api/sessions${project ? `?project=${project}` : ''}`),

  listSessionEvents: (sessionId: string, afterSeq = 0, limit = 200) =>
    request<ChatEvent[]>(`/api/sessions/${sessionId}/events?after_seq=${afterSeq}&limit=${limit}`),

  sendMessage: (sessionId: string, text: string) =>
    request<{ status: string; session_id: string }>(`/api/sessions/${sessionId}/messages`, {
      method: 'POST',
      body: { text },
    }),

  getDoctor: () => request<DoctorReport>('/api/doctor'),
  getHealth: () => request<HealthInfo>('/health'),
}
