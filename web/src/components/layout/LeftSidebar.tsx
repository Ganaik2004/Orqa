import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { useServerStore } from '../../store/store'
import type { Session, Worktree } from '../../api/types'
import { StatusDot } from '../shared/StatusDot'
import { NewProjectDialog } from '../dialogs/NewProjectDialog'
import './LeftSidebar.css'

// The read-only map of the daemon's world: projects -> worktrees -> sessions,
// each session carrying its lifecycle dot. The component owns NO data
// anymore — it reads slices of the shared store and triggers `load` once on
// mount. P8's live updates will write into the store behind its back, and
// this component will not change.
export function LeftSidebar() {
  const projects = useServerStore((s) => s.projects)
  const worktrees = useServerStore((s) => s.worktrees)
  const sessions = useServerStore((s) => s.sessions)
  const loading = useServerStore((s) => s.loading)
  const error = useServerStore((s) => s.error)
  const load = useServerStore((s) => s.load)
  const [newProjectOpen, setNewProjectOpen] = useState(false)

  useEffect(() => {
    void load()
  }, [load])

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
    <Link key={s.id} className="sidebar__session" to={`/session/${s.id}`}>
      <StatusDot state={s.state} />
      <span className="sidebar__session-name">{s.name ?? s.type}</span>
    </Link>
  )

  return (
    <div className="sidebar">
      <button type="button" className="sidebar__new" onClick={() => setNewProjectOpen(true)}>
        + New project
      </button>
      {loading && <p className="sidebar__note">Loading…</p>}
      {error && (
        <div className="sidebar__error">
          <p className="sidebar__note">{error}</p>
          <button type="button" className="sidebar__retry" onClick={() => void load()}>
            Retry
          </button>
        </div>
      )}
      {!loading && !error && visibleProjects.length === 0 && (
        <p className="sidebar__note">No projects yet. Create your first project.</p>
      )}
      {visibleProjects.map((project) => (
        <div key={project.id} className="sidebar__project">
          <Link className="sidebar__project-name" to={`/project/${project.id}`}>
            {project.name}
          </Link>
          {(worktreesByProject.get(project.id) ?? []).map((wt) => (
            <div key={wt.id} className="sidebar__worktree">
              <p className="sidebar__worktree-name">{wt.name ?? wt.branch}</p>
              {(sessionsByWorktree.get(wt.id) ?? []).map(sessionRow)}
            </div>
          ))}
          {(sessionsByWorktree.get(`project:${project.id}`) ?? []).map(sessionRow)}
        </div>
      ))}
      {newProjectOpen ? (
        <NewProjectDialog
          open
          onClose={() => setNewProjectOpen(false)}
          onCreated={() => {
            setNewProjectOpen(false)
            void load()
          }}
        />
      ) : null}
    </div>
  )
}
