import { useId, useState } from 'react'
import { createSession } from '../../api/client'
import { ApiError } from '../../api/errors'
import { Dialog } from '../ui/Dialog'
import '../ui/Dialog.css'
import './NewTerminalDialog.css'

interface NewTerminalDialogProps {
  open: boolean
  worktreeId: string
  onClose: () => void
  onCreated: () => void
}

// Start a plain terminal inside one worktree. A name is optional; the daemon
// names it "Terminal N" when none is given.
export function NewTerminalDialog({ open, worktreeId, onClose, onCreated }: NewTerminalDialogProps) {
  const formId = useId()
  const [name, setName] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const handleSubmit = async () => {
    setBusy(true)
    setError(null)
    try {
      await createSession({
        worktreeId,
        type: 'terminal',
        name: name.trim() || undefined,
      })
      onCreated()
    } catch (err) {
      if (err instanceof ApiError && err.detail) setError(err.detail)
      else setError('Could not start the terminal. Is the daemon running?')
    } finally {
      setBusy(false)
    }
  }

  return (
    <Dialog
      open={open}
      title="New terminal"
      onClose={onClose}
      footer={
        <>
          <button type="button" className="btn" disabled={busy} onClick={onClose}>
            Cancel
          </button>
          <button type="submit" form={formId} className="btn btn--primary" disabled={busy}>
            {busy ? 'Starting…' : 'Start terminal'}
          </button>
        </>
      }
    >
      <form
        id={formId}
        aria-label="New terminal"
        className="terminal-form"
        onSubmit={(event) => {
          event.preventDefault()
          void handleSubmit()
        }}
      >
        <label className="terminal-form__field">
          <span className="terminal-form__label">Name (optional)</span>
          <input
            className="terminal-form__input"
            value={name}
            onChange={(event) => setName(event.target.value)}
            placeholder="terminal-name"
            data-autofocus
          />
        </label>
        {error ? <p className="terminal-form__error">{error}</p> : null}
      </form>
    </Dialog>
  )
}
