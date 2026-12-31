import { useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api/client'
import { useApp, sessionOf, worktreesOf } from '../store/app'
import { Icon } from '../lib/icons'
import { CopyPath, EmptyState, TimeEl } from '../components/ui'

function AddProjectModal({ onClose, onAdded }: { onClose: () => void; onAdded: () => void }) {
  const [path, setPath] = useState('')
  const [name, setName] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const submit = async () => {
    if (!path.trim()) {
      setError('Path is required')
      return
    }
    setBusy(true)
    setError(null)
    try {
      await api.createProject({ path: path.trim(), name: name.trim() || undefined })
      onAdded()
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="overlay" onClick={(e) => e.target === e.currentTarget && !busy && onClose()}>
      <div className="modal md">
        <div className="modal-h">
          <Icon name="folderGit" className="lg" />
          <span>Add project</span>
          <button type="button" className="iconbtn" onClick={onClose} aria-label="Close">
            <Icon name="x" />
          </button>
        </div>
        <div className="modal-b">
          <div className="field">
            <label>
              Repository path <span className="req">*</span>
            </label>
            <input className="input mono" placeholder="/home/me/code/my-app" value={path} onChange={(e) => setPath(e.target.value)} autoFocus />
            <div className="hint">Absolute path to an existing git repository</div>
          </div>
          <div className="field">
            <label>
              Name <span className="muted cap">(optional)</span>
            </label>
            <input className="input" placeholder="my-app" value={name} onChange={(e) => setName(e.target.value)} />
          </div>
          {error && <div className="field err">{error}</div>}
        </div>
        <div className="modal-f">
          <button type="button" className="btn btn-sec" onClick={onClose} disabled={busy}>
            Cancel
          </button>
          <button type="button" className="btn btn-pri" onClick={submit} disabled={busy || !path.trim()}>
            <Icon name="plus" /> <span>Add project</span>
          </button>
        </div>
      </div>
    </div>
  )
}

export function Projects() {
  const projects = useApp((s) => s.projects)
  const worktrees = useApp((s) => s.worktrees)
  const sessions = useApp((s) => s.sessions)
  const loaded = useApp((s) => s.loaded)
  const hydrate = useApp((s) => s.hydrate)
  const [adding, setAdding] = useState(false)

  if (!loaded) {
    return (
      <div className="page">
        <div className="page-pad">
          <div className="cards-grid">
            <div className="skel skel-card" />
            <div className="skel skel-card" />
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="page">
      <div className="page-pad">
        <div className="page-head">
          <div>
            <div className="page-title">Projects</div>
            <div className="page-sub">Registered git repositories. Worktrees are created per task.</div>
          </div>
          <div className="head-actions">
            <button type="button" className="btn btn-pri" onClick={() => setAdding(true)}>
              <Icon name="plus" /> <span>Add project</span>
            </button>
          </div>
        </div>

        {projects.length === 0 ? (
          <div className="card">
            <EmptyState icon="folderGit" title="No projects registered" hint="Add an existing git repository to start orchestrating agents.">
              <button type="button" className="btn btn-pri" onClick={() => setAdding(true)}>
                <Icon name="plus" /> <span>Add project</span>
              </button>
            </EmptyState>
          </div>
        ) : (
          <div className="card list">
            {projects.map((p) => {
              const wts = worktreesOf(worktrees, p.id)
              const agents = wts.filter((w) => {
                const s = sessionOf(sessions, w.id)
                return s && ['working', 'waiting_for_human', 'idle', 'not_started'].includes(s.status)
              })
              return (
                <div className="lrow clickable" key={p.id}>
                  <Link className="grow" to={`/projects/${p.id}`} style={{ display: 'block', textDecoration: 'none', color: 'inherit' }}>
                    <div className="name">{p.name}</div>
                    <div className="sub">
                      <CopyPath path={p.repoPath} />
                    </div>
                  </Link>
                  <div className="sec muted">
                    {wts.length} worktree{wts.length === 1 ? '' : 's'} · {agents.length} agent{agents.length === 1 ? '' : 's'}
                  </div>
                  <div className="cap muted">
                    registered <TimeEl ts={p.createdAt} />
                  </div>
                  <div className="acts">
                    <Link className="btn btn-sec btn-sm" to={`/projects/${p.id}`}>
                      Open
                    </Link>
                    <button
                      type="button"
                      className="btn btn-danger-o btn-sm"
                      onClick={async () => {
                        if (!window.confirm(`Remove project "${p.name}"? Worktrees are not deleted.`)) return
                        try {
                          await api.removeProject(p.id)
                          await hydrate()
                        } catch (e) {
                          alert((e as Error).message)
                        }
                      }}
                    >
                      <Icon name="trash" /> <span>Remove</span>
                    </button>
                  </div>
                </div>
              )
            })}
          </div>
        )}
      </div>
      {adding && <AddProjectModal onClose={() => setAdding(false)} onAdded={() => { setAdding(false); void hydrate() }} />}
    </div>
  )
}
