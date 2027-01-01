import { useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api } from '../api/client'
import { useApp, sessionOf, worktreesOf } from '../store/app'
import { Icon, Spinner } from '../lib/icons'
import { Chip, CopyPath, EmptyState, StatusDot, StatusPill, TimeEl } from '../components/ui'

function CreateWorktreeModal({
  projectId,
  onClose,
  onDone,
}: {
  projectId: string
  onClose: () => void
  onDone: (worktreeId: string) => void | Promise<void>
}) {
  const [prompt, setPrompt] = useState('')
  const [branch, setBranch] = useState('')
  const [base, setBase] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const growPrompt = (el: HTMLTextAreaElement) => {
    el.style.height = 'auto'
    const max = Math.min(window.innerHeight * 0.4, 340)
    el.style.height = `${Math.min(max, el.scrollHeight)}px`
  }

  const submit = async () => {
    if (busy) return
    if (!prompt.trim()) {
      setError('Describe the task first')
      return
    }
    setBusy(true)
    setError(null)
    try {
      const created = await api.createWorktree({
        projectId,
        prompt: prompt.trim(),
        branch: branch.trim() || undefined,
        base: base.trim() || undefined,
      })
      await onDone(created.id)
    } catch (e) {
      setError((e as Error).message)
      setBusy(false)
    }
  }

  return (
    <div className="overlay" onClick={(e) => e.target === e.currentTarget && !busy && onClose()}>
      <div className="modal md">
        <div className="modal-h">
          <Icon name="branch" className="lg" />
          <span>New worktree & agent</span>
          <button type="button" className="iconbtn" onClick={onClose} disabled={busy} aria-label="Close">
            <Icon name="x" />
          </button>
        </div>
        <div className="modal-b">
          <div className="field">
            <label>
              Task prompt <span className="req">*</span>
            </label>
            <textarea
              className="textarea"
              rows={3}
              placeholder="Describe the task for the agent… e.g. Implement the login flow from docs/auth.md"
              value={prompt}
              onChange={(e) => {
                setPrompt(e.target.value)
                growPrompt(e.currentTarget)
              }}
              autoFocus
            />
            <div className="hint">Sent to the agent as its first message. 1 worktree = 1 agent session.</div>
          </div>
          <div className="field">
            <label>Branch name</label>
            <input className="input mono" placeholder="feat/login-flow" value={branch} onChange={(e) => setBranch(e.target.value)} />
          </div>
          <div className="field">
            <label>Base branch</label>
            <input className="input mono" placeholder="main" value={base} onChange={(e) => setBase(e.target.value)} />
          </div>
          {error && <div className="field err">{error}</div>}
        </div>
        <div className="modal-f">
          <button type="button" className="btn btn-sec" onClick={onClose} disabled={busy}>
            Cancel
          </button>
          <button type="button" className="btn btn-pri" onClick={() => void submit()} disabled={busy || !prompt.trim()}>
            {busy ? <Spinner /> : <Icon name="play" />}
            <span>{busy ? 'Creating worktree & starting agent…' : 'Create worktree & start agent'}</span>
          </button>
        </div>
      </div>
    </div>
  )
}

export function ProjectDetail() {
  const { projectId } = useParams()
  const navigate = useNavigate()
  const projects = useApp((s) => s.projects)
  const worktrees = useApp((s) => s.worktrees)
  const sessions = useApp((s) => s.sessions)
  const hydrate = useApp((s) => s.hydrate)
  const [creating, setCreating] = useState(false)

  const project = projects.find((p) => p.id === projectId)

  if (!project) {
    return (
      <div className="fullstate">
        <div className="fs-card">
          <div className="fs-ic">
            <Icon name="search" className="xl" />
          </div>
          <h1>Project not found</h1>
          <button type="button" className="btn btn-pri" onClick={() => navigate('/projects')}>
            <Icon name="arrowL" /> <span>Back to Projects</span>
          </button>
        </div>
      </div>
    )
  }

  const wts = worktreesOf(worktrees, project.id)

  return (
    <div className="page">
      <div className="page-pad">
        <div className="page-head">
          <div style={{ minWidth: 0 }}>
            <div className="crumbs">
              <Link to="/projects">Projects</Link>
              <Icon name="chevR" />
              <b>{project.name}</b>
            </div>
            <div className="page-title" style={{ marginTop: 6 }}>
              {project.name}
            </div>
            <div className="page-sub">
              <CopyPath path={project.repoPath} />
            </div>
          </div>
          <div className="head-actions">
            <button type="button" className="btn btn-pri" onClick={() => setCreating(true)}>
              <Icon name="plus" /> <span>New worktree</span>
            </button>
          </div>
        </div>

        <div className="group-h">
          <Icon name="branch" />
          <span>Worktrees</span>
          <span className="cnt">{wts.length}</span>
        </div>

        {wts.length === 0 ? (
          <div className="card">
            <EmptyState icon="branch" title="No worktrees yet" hint="Create one to start an agent — branch, folder and agent spawn happen in a single step.">
              <button type="button" className="btn btn-pri" onClick={() => setCreating(true)}>
                <Icon name="plus" /> <span>New worktree</span>
              </button>
            </EmptyState>
          </div>
        ) : (
          <div className="card list">
            {wts.map((w) => {
              const s = sessionOf(sessions, w.id)
              const st = s ? s.status : 'not_started'
              return (
                <div className="lrow clickable" key={w.id}>
                  <Link className="grow" to={`/worktrees/${w.id}`} style={{ display: 'block', textDecoration: 'none', color: 'inherit' }}>
                    <div style={{ display: 'flex', gap: 9, alignItems: 'center', flexWrap: 'wrap' }}>
                      <StatusDot status={st} />
                      <span className="name">{w.name || w.branch}</span>
                      <Chip text={`${w.branch} ← ${w.baseBranch || 'main'}`} tip={`${w.branch} ← ${w.baseBranch || 'main'}`} />
                    </div>
                    <div className="sub">
                      <span>
                        created <TimeEl ts={w.createdAt} />
                      </span>
                    </div>
                  </Link>
                  <StatusPill status={st} />
                  <div className="acts">
                    <Link className="btn btn-sec btn-sm" to={`/worktrees/${w.id}`}>
                      Open
                    </Link>
                    <button
                      type="button"
                      className="btn btn-danger-o btn-sm"
                      onClick={async () => {
                        if (!window.confirm(`Delete worktree "${w.name || w.branch}"?`)) return
                        try {
                          await api.removeWorktree(w.id, true)
                          await hydrate()
                        } catch (e) {
                          alert((e as Error).message)
                        }
                      }}
                    >
                      <Icon name="trash" /> <span>Delete</span>
                    </button>
                  </div>
                </div>
              )
            })}
          </div>
        )}
      </div>
      {creating && (
        <CreateWorktreeModal
          projectId={project.id}
          onClose={() => setCreating(false)}
          onDone={async (worktreeId) => {
            try {
              await hydrate()
            } catch {
              /* the workspace retries on the next connection update */
            }
            setCreating(false)
            navigate(`/worktrees/${worktreeId}`)
          }}
        />
      )}
    </div>
  )
}
