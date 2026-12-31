import { useApp } from '../store/app'
import { Link, useSearchParams } from 'react-router-dom'
import { Icon } from '../lib/icons'
import { Chip, EmptyState, StatusDot, StatusPill, TimeEl } from '../components/ui'
import { middleTrunc } from '../lib/format'
import type { AgentSession } from '../lib/types'

type GroupKey = 'needs' | 'working' | 'idle' | 'finished'

function groupOf(state: AgentSession['status']): GroupKey {
  if (state === 'waiting_for_human') return 'needs'
  if (state === 'working' || state === 'not_started') return 'working'
  if (state === 'idle') return 'idle'
  return 'finished'
}

export function Dashboard() {
  const sessions = useApp((s) => s.sessions)
  const worktrees = useApp((s) => s.worktrees)
  const projects = useApp((s) => s.projects)
  const loaded = useApp((s) => s.loaded)
  const [params, setParams] = useSearchParams()
  const filter = params.get('project') || ''

  const rows = sessions
    .map((session) => {
      const wt = worktrees.find((w) => w.id === session.worktreeId)
      const proj = projects.find((p) => p.id === session.projectId)
      return { session, worktree: wt, project: proj }
    })
    .filter((r) => r.worktree && r.project)
    .filter((r) => !filter || r.project!.id === filter)

  if (!loaded) {
    return (
      <div className="page">
        <div className="page-pad">
          <div className="cards-grid">
            <div className="skel skel-card" />
            <div className="skel skel-card" />
            <div className="skel skel-card" />
          </div>
        </div>
      </div>
    )
  }

  if (projects.length === 0) {
    return (
      <div className="page">
        <div className="page-pad">
          <div className="page-head">
            <div>
              <div className="page-title">Dashboard</div>
              <div className="page-sub">Every agent, every project — who needs you right now.</div>
            </div>
          </div>
          <EmptyState icon="folderGit" title="No projects yet" hint="Add a git repository to start orchestrating agents.">
            <Link className="btn btn-pri" to="/projects">
              <Icon name="plus" /> <span>Add project</span>
            </Link>
          </EmptyState>
        </div>
      </div>
    )
  }

  const groups: Record<GroupKey, typeof rows> = { needs: [], working: [], idle: [], finished: [] }
  rows.forEach((r) => groups[groupOf(r.session.status)].push(r))

  const section = (key: GroupKey, title: string, icon: string, warn = false) => {
    const list = groups[key]
    if (!list.length) return null
    return (
      <div key={key}>
        <div className={`group-h${warn ? ' warn' : ''}`}>
          <Icon name={icon} />
          <span>{title}</span>
          <span className="cnt">{list.length}</span>
        </div>
        <div className="cards-grid">
          {list.map((r) => (
            <Link
              key={r.session.id}
              className={`card agent-card${r.session.status === 'waiting_for_human' ? ' needs' : ''}`}
              to={`/worktrees/${r.worktree!.id}`}
            >
              <div className="row1">
                <StatusDot status={r.session.status} />
                <span className="title">{r.worktree!.name || r.worktree!.branch}</span>
                <StatusPill status={r.session.status} />
              </div>
              <div className="chips">
                <span className="chip" title={r.project!.name}>
                  <Icon name="folder" />
                  <span className="trunc">{r.project!.name}</span>
                </span>
                <Chip text={r.worktree!.branch} tip={`Branch ${r.worktree!.branch}`} />
              </div>
              <div className="preview">{r.session.exitReason ? middleTrunc(r.session.exitReason, 90) : 'No activity recorded'}</div>
              <div className="time">
                <Icon name="clock" /> <TimeEl ts={r.session.lastActivityAt} />
              </div>
            </Link>
          ))}
        </div>
      </div>
    )
  }

  return (
    <div className="page">
      <div className="page-pad">
        <div className="page-head">
          <div>
            <div className="page-title">Dashboard</div>
            <div className="page-sub">Every agent, every project — who needs you right now.</div>
          </div>
          <div className="head-actions">
            <label className="cap muted" htmlFor="dash-filter">
              Filter
            </label>
            <select
              id="dash-filter"
              className="select sm"
              value={filter}
              onChange={(e) => setParams(e.target.value ? { project: e.target.value } : {})}
            >
              <option value="">All projects</option>
              {projects.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name}
                </option>
              ))}
            </select>
          </div>
        </div>

        {sessions.length === 0 ? (
          <EmptyState icon="chat" title="No agents yet" hint="Create a worktree to start an agent.">
            <Link className="btn btn-pri" to="/projects">
              <Icon name="folder" /> <span>Open projects</span>
            </Link>
          </EmptyState>
        ) : (
          <>
            {section('needs', 'Needs you', 'alert', true)}
            {section('working', 'Working', 'loader')}
            {section('idle', 'Idle', 'clock')}
            {section('finished', 'Done & exited', 'checkCircle')}
          </>
        )}
      </div>
    </div>
  )
}
