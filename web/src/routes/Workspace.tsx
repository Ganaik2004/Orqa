import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { api } from '../api/client'
import { useApp, sessionOf } from '../store/app'
import { Icon } from '../lib/icons'
import { ChatPane } from '../components/ChatPane'
import { Chip, StatusPill } from '../components/ui'

type WorkspaceTab = 'chat' | 'changes'

export function Workspace() {
  const { worktreeId } = useParams()
  const navigate = useNavigate()
  const worktrees = useApp((s) => s.worktrees)
  const sessions = useApp((s) => s.sessions)
  const projects = useApp((s) => s.projects)
  const hydrate = useApp((s) => s.hydrate)
  const [searchParams, setSearchParams] = useSearchParams()
  const tab: WorkspaceTab = searchParams.get('tab') === 'changes' ? 'changes' : 'chat'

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
  const status = session ? session.status : 'not_started'

  const setTab = (next: WorkspaceTab) => {
    setSearchParams(next === 'changes' ? { tab: 'changes' } : {}, { replace: true })
  }

  const markDone = async () => {
    try {
      await api.markWorktreeDone(worktree.id)
      await hydrate()
    } catch (e) {
      alert((e as Error).message)
    }
  }

  const removeWorktree = async () => {
    if (!window.confirm(`Delete worktree "${worktree.name || worktree.branch}"?`)) return
    try {
      await api.removeWorktree(worktree.id, true)
      await hydrate()
      navigate('/projects')
    } catch (e) {
      alert((e as Error).message)
    }
  }

  return (
    <div className="page ws-mode">
      <header className="ws-head">
        <div className="crumbs">
          <Link to={`/projects/${worktree.projectId}`}>{project?.name}</Link>
          <Icon name="chevR" />
          <b>{worktree.name || worktree.branch}</b>
        </div>
        <Chip text={`${worktree.branch} ← ${worktree.baseBranch || 'main'}`} accent />
        <StatusPill status={status} />
        <div className="acts">
          <button type="button" className="btn btn-sec btn-sm" onClick={() => void markDone()}>
            <Icon name="checkCircle" /> <span>Mark done</span>
          </button>
          <button type="button" className="btn btn-danger-o btn-sm" onClick={() => void removeWorktree()}>
            <Icon name="trash" /> <span>Delete</span>
          </button>
        </div>
      </header>

      <div className="ws-tabs" role="tablist" aria-label="Workspace panes">
        <button
          type="button"
          role="tab"
          aria-selected={tab === 'chat'}
          className={tab === 'chat' ? 'active' : ''}
          onClick={() => setTab('chat')}
        >
          Chat
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={tab === 'changes'}
          className={tab === 'changes' ? 'active' : ''}
          onClick={() => setTab('changes')}
        >
          Changes
        </button>
      </div>

      <div className="ws-body" data-tab={tab}>
        <ChatPane key={session?.id ?? 'none'} session={session} />

        <aside className="changes-pane" aria-label="Changes">
          <div className="changes-scroll">
            <div className="panel-h">
              <Icon name="gitDiff" />
              <span>Changes</span>
            </div>
            <div className="cleanstate">
              <span>Review &amp; ship is not available yet.</span>
            </div>
          </div>
        </aside>
      </div>
    </div>
  )
}
