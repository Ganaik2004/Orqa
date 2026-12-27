import { useServerStore } from '../../store/store'
import './StorageSetting.css'

// A plain picture of how much the daemon is tracking. The counts come from
// the store (server state); the data lives in ~/.orqa on this machine.
export function StorageSetting() {
  const projects = useServerStore((s) => s.projects)
  const worktrees = useServerStore((s) => s.worktrees)
  const sessions = useServerStore((s) => s.sessions)

  return (
    <section className="storage-setting">
      <h2 className="storage-setting__heading">Storage</h2>
      <p className="storage-setting__description">
        orqa keeps its data in <code>~/.orqa</code> on this machine.
      </p>
      <dl className="storage-setting__facts">
        <dt>Projects</dt>
        <dd>{projects.length}</dd>
        <dt>Worktrees</dt>
        <dd>{worktrees.length}</dd>
        <dt>Sessions</dt>
        <dd>{sessions.length}</dd>
      </dl>
    </section>
  )
}
