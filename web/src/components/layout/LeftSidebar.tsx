import { useEffect, useState } from 'react'
import { listProjects, listSessions, listWorktrees } from '../../api/client'
import type { Project, Session, Worktree } from '../../api/types'
import { StatusDot } from '../shared/StatusDot'
import './LeftSidebar.css'

// The read-only map of the daemon's world: projects -> worktrees -> sessions,
// each session carrying its lifecycle dot. No writes, no actions (P10), no
// live updates (P8). Fetching lives here for now; module 10 moves the data
// into the shared store.
export function LeftSidebar() {
  const [projects, setProjects] = useState<Project[]>([])
  const [worktrees, setWorktrees] = useState<Worktree[]>([])
  const [sessions, setSessions] = useState<Session[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [reloadKey, setReloadKey] = useState(0)

  // State resets belong to the EVENT that triggers them, never to the
  // effect — the effect's only job is to synchronize with the daemon.
  const reload = () => {
    setLoading(true)
    setError(null)
    setReloadKey((k) => k + 1)
  }

  useEffect(() => {
    let cancelled = false
    Promise.all([listProjects(), listWorktrees(), listSessions()])
      .then(([p, w, s]) => {
        if (cancelled) return
        setProjects(p)
        setWorktrees(w)
        setSessions(s)
      })
      .catch(() => {
        if (!cancelled) setError('Cannot load the sidebar. Is the daemon running?')
      })
      .finally(() => {
        if (!cancelled) setLoading(false)
      })
    return () => {
      cancelled = true
    }
  }, [reloadKey])

  const visibleProjects = projects.filter((p) => !p.hidden)
  const worktreesByProject = new Map<string, Worktree[]>()
  for (const wt of worktrees) {
    if (wt.hiddenAt) continue
    const list = worktreesByProject.get(wt.projectId) ?? []
    list.push(wt)
    worktreesByProject.set(wt.projectId, list)
  }
  const sessionsByWorktree = new Map<string, Session[]>()
  for (const s of sessions) {
    if (s.archivedAt) continue
    const key = s.worktreeId ?? `project:${s.projectId}`
    const list = sessionsByWorktree.get(key) ?? []
    list.push(s)
    sessionsByWorktree.set(key, list)
  }

  const sessionRow = (s: Session) => (
    <div key={s.id} className="sidebar__session">
      <StatusDot state={s.state} />
      <span className="sidebar__session-name">{s.name ?? s.type}</span>
    </div>
  )

  return (
    <div className="sidebar">
      {loading && <p className="sidebar__note">Loading…</p>}
      {error && (
        <div className="sidebar__error">
          <p className="sidebar__note">{error}</p>
          <button type="button" className="sidebar__retry" onClick={reload}>
            Retry
          </button>
        </div>
      )}
      {!loading && !error && visibleProjects.length === 0 && (
        <p className="sidebar__note">No projects yet. Create one with `orqa project add`.</p>
      )}
      {visibleProjects.map((project) => (
        <div key={project.id} className="sidebar__project">
          <p className="sidebar__project-name">{project.name}</p>
          {(worktreesByProject.get(project.id) ?? []).map((wt) => (
            <div key={wt.id} className="sidebar__worktree">
              <p className="sidebar__worktree-name">{wt.name ?? wt.branch}</p>
              {(sessionsByWorktree.get(wt.id) ?? []).map(sessionRow)}
            </div>
          ))}
          {(sessionsByWorktree.get(`project:${project.id}`) ?? []).map(sessionRow)}
        </div>
      ))}
    </div>
  )
}
