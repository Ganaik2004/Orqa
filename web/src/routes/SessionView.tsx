import { useParams } from 'react-router-dom'
import { useServerStore } from '../store/store'
import { StatusDot } from '../components/shared/StatusDot'
import { TerminalPane } from '../components/terminal/TerminalPane'

// One session's read-only facts — the honest answer to "what is this agent
// doing?" without any write actions (those arrive in P10/P14).
export function SessionView() {
  const { sessionId } = useParams()
  const sessions = useServerStore((s) => s.sessions)
  const wsClient = useServerStore((s) => s.wsClient)

  const session = sessions.find((s) => s.id === sessionId)
  if (!session) {
    return <p className="app__content-note">Session not found.</p>
  }

  return (
    <div className="session-view">
      <h1 className="session-view__title">
        <StatusDot state={session.state} />
        <span>{session.name ?? session.type}</span>
      </h1>
      <dl className="session-view__facts">
        <dt>state</dt>
        <dd>{session.state}</dd>
        <dt>type</dt>
        <dd>{session.type}</dd>
        <dt>tmux session</dt>
        <dd>{session.tmuxName}</dd>
        <dt>last change</dt>
        <dd>{session.lastTransitionAt}</dd>
        {session.reason && (
          <>
            <dt>reason</dt>
            <dd>{session.reason}</dd>
          </>
        )}
        {session.initialPrompt && (
          <>
            <dt>initial prompt</dt>
            <dd className="session-view__prompt">{session.initialPrompt}</dd>
          </>
        )}
      </dl>
      <div className="session-view__terminal">
        {wsClient ? (
          <TerminalPane sessionId={session.id} sessionState={session.state} client={wsClient} />
        ) : null}
      </div>
    </div>
  )
}
