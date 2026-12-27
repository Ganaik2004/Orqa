import { useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { useServerStore } from '../store/store'
import { StatusDot } from '../components/shared/StatusDot'
import { ConfirmDialog } from '../components/ui/ConfirmDialog'
import { deleteProject } from '../api/client'
import { ApiError } from '../api/errors'

// One project's detail: its worktrees, and each worktree's sessions with
// their dots. Data comes straight from the store — the M10 payoff: a second
// screen with zero props and zero extra fetches. P10 adds the first
// destructive action here: delete, always behind a confirm dialog.
export function ProjectView() {
  const { projectId } = useParams()
  const navigate = useNavigate()
  const projects = useServerStore((s) => s.projects)
  const worktrees = useServerStore((s) => s.worktrees)
  const sessions = useServerStore((s) => s.sessions)
  const load = useServerStore((s) => s.load)
  const [confirmOpen, setConfirmOpen] = useState(false)
  const [deleting, setDeleting] = useState(false)
  const [deleteError, setDeleteError] = useState<string | null>(null)

  const project = projects.find((p) => p.id === projectId)
  if (!project) {
    return <p className="app__content-note">Project not found.</p>
  }

  const wts = worktrees.filter((w) => w.projectId === project.id && !w.hiddenAt)

  const handleDelete = async () => {
    setDeleting(true)
    setDeleteError(null)
    try {
      await deleteProject(project.id)
      setConfirmOpen(false)
      void load()
      navigate('/')
    } catch (err) {
      if (err instanceof ApiError && err.detail) setDeleteError(err.detail)
      else setDeleteError('Could not delete the project. Is the daemon running?')
    } finally {
      setDeleting(false)
    }
  }

  return (
    <div className="project-view">
      <div className="project-view__header">
        <div>
          <h1 className="project-view__title">{project.name}</h1>
          <p className="project-view__path">{project.path}</p>
        </div>
        <button type="button" className="project-view__delete" onClick={() => setConfirmOpen(true)}>
          Delete project
        </button>
      </div>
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
      <ConfirmDialog
        open={confirmOpen}
        title="Delete project"
        message={`Delete "${project.name}"? Its worktrees and sessions go with it.`}
        confirmLabel="Delete"
        danger
        busy={deleting}
        error={deleteError}
        onConfirm={() => void handleDelete()}
        onCancel={() => setConfirmOpen(false)}
      />
    </div>
  )
}
