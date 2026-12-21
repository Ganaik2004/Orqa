import { Link, useParams } from 'react-router-dom'
import { useServerStore } from '../store/store'
import { StatusDot } from '../components/shared/StatusDot'

// One project's read-only detail: its worktrees, and each worktree's
// sessions with their dots. Data comes straight from the store — the M10
// payoff: a second screen with zero props and zero extra fetches.
export function ProjectView() {
  const { projectId } = useParams()
  const projects = useServerStore((s) => s.projects)
  const worktrees = useServerStore((s) => s.worktrees)
  const sessions = useServerStore((s) => s.sessions)

  const project = projects.find((p) => p.id === projectId)
  if (!project) {
    return <p className="app__content-note">Project not found.</p>
  }

  const wts = worktrees.filter((w) => w.projectId === project.id && !w.hiddenAt)

  return (
    <div className="project-view">
      <h1 className="project-view__title">{project.name}</h1>
      <p className="project-view__path">{project.path}</p>
      {wts.length === 0 && <p className="app__content-note">No worktrees yet.</p>}
      {wts.map((wt) => {
        const wtSessions = sessions.filter((s) => s.worktreeId === wt.id && !s.archivedAt)
        return (
          <section key={wt.id} className="project-view__worktree">
            <h2 className="project-view__worktree-name">{wt.name ?? wt.branch}</h2>
            {wtSessions.length === 0 && <p className="app__content-note">No sessions yet.</p>}
            <ul className="project-view__sessions">
              {wtSessions.map((s) => (
                <li key={s.id}>
                  <Link className="project-view__session" to={`/session/${s.id}`}>
                    <StatusDot state={s.state} />
                    <span>{s.name ?? s.type}</span>
                  </Link>
                </li>
              ))}
            </ul>
          </section>
        )
      })}
    </div>
  )
}
