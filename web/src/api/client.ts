import { ApiError } from './errors'
import type { Project, Session, Worktree } from './types'

// P6's gate: every browser write (non-GET) must carry this header, or the
// daemon answers 403 before the route runs. GETs are exempt (safe methods).
const CSRF_HEADER = 'x-orqa-csrf'

interface RequestOptions {
  method?: 'GET' | 'POST' | 'DELETE'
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
    throw new ApiError(`Request to ${path} failed`, response.status)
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
