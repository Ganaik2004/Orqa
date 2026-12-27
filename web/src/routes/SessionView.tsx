import { useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { useServerStore } from '../store/store'
import { StatusDot } from '../components/shared/StatusDot'
import { TerminalPane } from '../components/terminal/TerminalPane'
import { ConfirmDialog } from '../components/ui/ConfirmDialog'
import { RenameDialog } from '../components/dialogs/RenameDialog'
import { renameSession, terminateSession } from '../api/client'
import { ApiError } from '../api/errors'

// One session's facts + terminal, and now its actions: rename and terminate.
// Terminate navigates back to the project after it succeeds — the session is
// gone, so staying here would show a dead page.
export function SessionView() {
  const { sessionId } = useParams()
  const navigate = useNavigate()
  const sessions = useServerStore((s) => s.sessions)
  const wsClient = useServerStore((s) => s.wsClient)
  const load = useServerStore((s) => s.load)
  const [renameOpen, setRenameOpen] = useState(false)
  const [terminateOpen, setTerminateOpen] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const session = sessions.find((s) => s.id === sessionId)
  if (!session) {
    return <p className="app__content-note">Session not found.</p>
  }

  const handleRename = async (name: string) => {
    setBusy(true)
    setError(null)
    try {
      await renameSession(session.id, name)
      setRenameOpen(false)
      void load()
    } catch (err) {
      if (err instanceof ApiError && err.detail) setError(err.detail)
      else setError('Could not rename the session. Is the daemon running?')
    } finally {
      setBusy(false)
    }
  }

  const handleTerminate = async () => {
    setBusy(true)
    setError(null)
    try {
      await terminateSession(session.id)
      setTerminateOpen(false)
      void load()
      navigate(`/project/${session.projectId}`)
    } catch (err) {
      if (err instanceof ApiError && err.detail) setError(err.detail)
      else setError('Could not terminate the session. Is the daemon running?')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="session-view">
      <div className="session-view__header">
        <h1 className="session-view__title">
          <StatusDot state={session.state} />
          <span>{session.name ?? session.type}</span>
        </h1>
        <div className="session-view__actions">
          <button
            type="button"
            className="session-view__action"
            onClick={() => {
              setError(null)
              setRenameOpen(true)
            }}
          >
            Rename
          </button>
          <button
            type="button"
            className="session-view__action session-view__action--danger"
            onClick={() => {
              setError(null)
              setTerminateOpen(true)
            }}
          >
            Terminate
          </button>
        </div>
      </div>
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
      {renameOpen ? (
        <RenameDialog
          open
          title="Rename session"
          label="Name"
          initialName={session.name ?? session.type}
          busy={busy}
          error={error}
          onSave={(name) => void handleRename(name)}
          onCancel={() => setRenameOpen(false)}
        />
      ) : null}
      <ConfirmDialog
        open={terminateOpen}
        title="Terminate session"
        message={`Terminate "${session.name ?? session.type}"?`}
        confirmLabel="Terminate session"
        danger
        busy={busy}
        error={error}
        onConfirm={() => void handleTerminate()}
        onCancel={() => setTerminateOpen(false)}
      />
    </div>
  )
}
