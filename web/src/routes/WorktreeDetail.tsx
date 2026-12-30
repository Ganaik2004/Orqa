import { Link, useNavigate, useParams } from 'react-router-dom'
import { useApp, sessionOf } from '../store/app'
import { Icon } from '../lib/icons'
import { Chip, StatusPill, TimeEl } from '../components/ui'

const STATE_DESC: Record<string, string> = {
  working: 'The agent is currently running a turn.',
  waiting_for_human: 'The agent is waiting for a human to answer.',
  idle: 'The agent is idle — send a prompt to wake it.',
  done: 'The agent has been marked done.',
  exited: 'The agent process has exited.',
  not_started: 'The agent has not started yet.',
}

export function WorktreeDetail() {
  const { worktreeId } = useParams()
  const navigate = useNavigate()
  const worktrees = useApp((s) => s.worktrees)
  const sessions = useApp((s) => s.sessions)
  const projects = useApp((s) => s.projects)

  const worktree = worktrees.find((w) => w.id === worktreeId)

  if (!worktree) {
    return (
      <div className="fullstate">
        <div className="fs-card">
          <div className="fs-ic">
            <Icon name="search" className="xl" />
          </div>
          <h1>Worktree not found</h1>
          <button type="button" className="btn btn-pri" onClick={() => navigate('/projects')}>
            <Icon name="arrowL" /> <span>Back to Projects</span>
          </button>
        </div>
      </div>
    )
  }

  const project = projects.find((p) => p.id === worktree.projectId)
  const session = sessionOf(sessions, worktree.id)
  const st = session ? session.state : 'not_started'

  return (
    <div className="page">
      <div className="page-pad">
        <div className="page-head">
          <div style={{ minWidth: 0 }}>
            <div className="crumbs">
              <Link to={`/projects/${project?.id}`}>{project?.name}</Link>
              <Icon name="chevR" />
              <b>{worktree.name || worktree.branch}</b>
            </div>
            <div className="page-title" style={{ marginTop: 6 }}>
              {worktree.name || worktree.branch}
            </div>
            <div style={{ display: 'flex', gap: 7, marginTop: 6, flexWrap: 'wrap' }}>
              <Chip text={`${worktree.branch} ← ${worktree.baseBranch || 'main'}`} accent tip={`${worktree.branch} ← ${worktree.baseBranch || 'main'}`} />
              <StatusPill status={st} />
            </div>
          </div>
        </div>

        {session ? (
          <div className="card" style={{ padding: '16px 18px', display: 'flex', flexDirection: 'column', gap: 12 }}>
            <div>
              <div className="group-h" style={{ margin: 0 }}>
                <Icon name="sparkles" />
                <span>Agent session</span>
              </div>
              <div className="sec muted">{session.id}</div>
            </div>

            <div>
              <div className="sec muted cap">Status</div>
              <div style={{ marginTop: 4 }}>
                <StatusPill status={st} /> <span className="sec muted">{STATE_DESC[st]}</span>
              </div>
            </div>

            {session.initialPrompt && (
              <div>
                <div className="sec muted cap">Initial prompt</div>
                <p style={{ marginTop: 4, whiteSpace: 'pre-wrap' }}>{session.initialPrompt}</p>
              </div>
            )}

            {session.reason && (
              <div>
                <div className="sec muted cap">Reason</div>
                <p style={{ marginTop: 4 }}>{session.reason}</p>
              </div>
            )}

            <div className="cap muted">
              last change <TimeEl ts={session.lastTransitionAt} />
            </div>
          </div>
        ) : (
          <div className="card">
            <div className="empty">
              <h3>No agent session yet</h3>
              <p>This worktree has no agent session. Create a worktree with a task prompt to start one.</p>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
