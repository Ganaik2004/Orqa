import { useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { useServerStore } from '../store/store'
import type { Worktree } from '../api/types'
import { StatusDot } from '../components/shared/StatusDot'
import { ConfirmDialog } from '../components/ui/ConfirmDialog'
import { NewWorktreeDialog } from '../components/dialogs/NewWorktreeDialog'
import { NewAgentDialog } from '../components/dialogs/NewAgentDialog'
import { NewTerminalDialog } from '../components/dialogs/NewTerminalDialog'
import { RenameDialog } from '../components/dialogs/RenameDialog'
import { deleteProject, deleteWorktree, doneWorktree, renameWorktree, setProjectHidden } from '../api/client'
import { ApiError } from '../api/errors'

// One project's detail: its worktrees, and each worktree's sessions with
// their dots. Data comes straight from the store. P10 turns the page from a
// read-only view into a control room — create/rename/done/delete worktrees
// and delete the project, every destructive action behind a confirm dialog.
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
  const [hideOpen, setHideOpen] = useState(false)
  const [hiding, setHiding] = useState(false)
  const [hideError, setHideError] = useState<string | null>(null)

  const [newWorktreeOpen, setNewWorktreeOpen] = useState(false)
  const [renameTarget, setRenameTarget] = useState<Worktree | null>(null)
  const [doneTarget, setDoneTarget] = useState<Worktree | null>(null)
  const [deleteTarget, setDeleteTarget] = useState<Worktree | null>(null)
  const [agentTarget, setAgentTarget] = useState<Worktree | null>(null)
  const [terminalTarget, setTerminalTarget] = useState<Worktree | null>(null)
  const [actionBusy, setActionBusy] = useState(false)
  const [actionError, setActionError] = useState<string | null>(null)

  const project = projects.find((p) => p.id === projectId)
  if (!project) {
    return <p className="app__content-note">Project not found.</p>
  }

  const wts = worktrees.filter((w) => w.projectId === project.id && !w.hiddenAt)

  const handleDeleteProject = async () => {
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

  const handleHide = async () => {
    setHiding(true)
    setHideError(null)
    try {
      await setProjectHidden(project.id, true)
      setHideOpen(false)
      void load()
      navigate('/')
    } catch (err) {
      if (err instanceof ApiError && err.detail) setHideError(err.detail)
      else setHideError('Could not hide the project. Is the daemon running?')
    } finally {
      setHiding(false)
    }
  }

  const handleRename = async (name: string) => {
    if (!renameTarget) return
    setActionBusy(true)
    setActionError(null)
    try {
      await renameWorktree(renameTarget.id, name)
      setRenameTarget(null)
      void load()
    } catch (err) {
      if (err instanceof ApiError && err.detail) setActionError(err.detail)
      else setActionError('Could not rename the worktree. Is the daemon running?')
    } finally {
      setActionBusy(false)
    }
  }

  const handleDone = async () => {
    if (!doneTarget) return
    setActionBusy(true)
    setActionError(null)
    try {
      await doneWorktree(doneTarget.id)
      setDoneTarget(null)
      void load()
    } catch (err) {
      if (err instanceof ApiError && err.detail) setActionError(err.detail)
      else setActionError('Could not mark the worktree done. Is the daemon running?')
    } finally {
      setActionBusy(false)
    }
  }

  const handleDeleteWorktree = async () => {
    if (!deleteTarget) return
    setActionBusy(true)
    setActionError(null)
    try {
      await deleteWorktree(deleteTarget.id)
      setDeleteTarget(null)
      void load()
    } catch (err) {
      if (err instanceof ApiError && err.detail) setActionError(err.detail)
      else setActionError('Could not delete the worktree. Is the daemon running?')
    } finally {
      setActionBusy(false)
    }
  }

  return (
    <div className="project-view">
      <div className="project-view__header">
        <div>
          <h1 className="project-view__title">{project.name}</h1>
          <p className="project-view__path">{project.path}</p>
        </div>
        <div className="project-view__actions">
          <button type="button" className="project-view__new" onClick={() => setNewWorktreeOpen(true)}>
            New worktree
          </button>
          <button type="button" className="project-view__new" onClick={() => setHideOpen(true)}>
            Hide project
          </button>
          <button type="button" className="project-view__delete" onClick={() => setConfirmOpen(true)}>
            Delete project
          </button>
        </div>
      </div>
      {wts.length === 0 && <p className="app__content-note">No worktrees yet.</p>}
      {wts.map((wt) => {
        const wtSessions = sessions.filter((s) => s.worktreeId === wt.id && !s.archivedAt)
        return (
          <section key={wt.id} className="project-view__worktree">
            <div className="project-view__worktree-header">
              <h2 className="project-view__worktree-name">{wt.name ?? wt.branch}</h2>
              <div className="project-view__worktree-actions">
                <button
                  type="button"
                  className="project-view__worktree-action"
                  onClick={() => setAgentTarget(wt)}
                >
                  New agent
                </button>
                <button
                  type="button"
                  className="project-view__worktree-action"
                  onClick={() => setTerminalTarget(wt)}
                >
                  New terminal
                </button>
                <button
                  type="button"
                  className="project-view__worktree-action"
                  onClick={() => {
                    setActionError(null)
                    setRenameTarget(wt)
                  }}
                >
                  Rename
                </button>
                <button
                  type="button"
                  className="project-view__worktree-action"
                  onClick={() => {
                    setActionError(null)
                    setDoneTarget(wt)
                  }}
                >
                  Done
                </button>
                <button
                  type="button"
                  className="project-view__worktree-action project-view__worktree-action--danger"
                  onClick={() => {
                    setActionError(null)
                    setDeleteTarget(wt)
                  }}
                >
                  Delete worktree
                </button>
              </div>
            </div>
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
        onConfirm={() => void handleDeleteProject()}
        onCancel={() => setConfirmOpen(false)}
      />
      <ConfirmDialog
        open={hideOpen}
        title="Hide project"
        message={`Hide "${project.name}"? You can unhide it later in Settings.`}
        confirmLabel="Hide"
        busy={hiding}
        error={hideError}
        onConfirm={() => void handleHide()}
        onCancel={() => setHideOpen(false)}
      />
      {newWorktreeOpen ? (
        <NewWorktreeDialog
          open
          projectId={project.id}
          onClose={() => setNewWorktreeOpen(false)}
          onCreated={() => {
            setNewWorktreeOpen(false)
            void load()
          }}
        />
      ) : null}
      {agentTarget ? (
        <NewAgentDialog
          open
          worktreeId={agentTarget.id}
          onClose={() => setAgentTarget(null)}
          onCreated={() => {
            setAgentTarget(null)
            void load()
          }}
        />
      ) : null}
      {terminalTarget ? (
        <NewTerminalDialog
          open
          worktreeId={terminalTarget.id}
          onClose={() => setTerminalTarget(null)}
          onCreated={() => {
            setTerminalTarget(null)
            void load()
          }}
        />
      ) : null}
      {renameTarget ? (
        <RenameDialog
          open
          title="Rename worktree"
          label="Name"
          initialName={renameTarget.name ?? renameTarget.branch}
          busy={actionBusy}
          error={actionError}
          onSave={(name) => void handleRename(name)}
          onCancel={() => setRenameTarget(null)}
        />
      ) : null}
      <ConfirmDialog
        open={doneTarget !== null}
        title="Mark worktree done"
        message={`Mark "${doneTarget?.name ?? doneTarget?.branch}" done? Its agent sessions will be closed.`}
        confirmLabel="Mark done"
        busy={actionBusy}
        error={actionError}
        onConfirm={() => void handleDone()}
        onCancel={() => setDoneTarget(null)}
      />
      <ConfirmDialog
        open={deleteTarget !== null}
        title="Delete worktree"
        message={`Delete "${deleteTarget?.name ?? deleteTarget?.branch}"? Files stay on disk.`}
        confirmLabel="Delete"
        danger
        busy={actionBusy}
        error={actionError}
        onConfirm={() => void handleDeleteWorktree()}
        onCancel={() => setDeleteTarget(null)}
      />
    </div>
  )
}
