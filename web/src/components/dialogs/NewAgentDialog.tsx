import { useId, useState } from 'react'
import { createSession } from '../../api/client'
import { ApiError } from '../../api/errors'
import { Dialog } from '../ui/Dialog'
import '../ui/Dialog.css'
import './NewAgentDialog.css'

interface NewAgentDialogProps {
  open: boolean
  worktreeId: string
  onClose: () => void
  onCreated: () => void
}

// Start a coding agent inside one worktree. The prompt is the task the agent
// should work on; a name is optional (the daemon derives one from the prompt
// otherwise). Everything is optional here — the daemon is the one that does
// the real validation.
export function NewAgentDialog({ open, worktreeId, onClose, onCreated }: NewAgentDialogProps) {
  const formId = useId()
  const [prompt, setPrompt] = useState('')
  const [name, setName] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const handleSubmit = async () => {
    setBusy(true)
    setError(null)
    try {
      await createSession({
        worktreeId,
        type: 'agent',
        prompt: prompt.trim() || undefined,
        name: name.trim() || undefined,
      })
      onCreated()
    } catch (err) {
      if (err instanceof ApiError && err.detail) setError(err.detail)
      else setError('Could not start the agent. Is the daemon running?')
    } finally {
      setBusy(false)
    }
  }

  return (
    <Dialog
      open={open}
      title="New agent"
      onClose={onClose}
      footer={
        <>
          <button type="button" className="btn" disabled={busy} onClick={onClose}>
            Cancel
          </button>
          <button type="submit" form={formId} className="btn btn--primary" disabled={busy}>
            {busy ? 'Starting…' : 'Start agent'}
          </button>
        </>
      }
    >
      <form
        id={formId}
        aria-label="New agent"
        className="agent-form"
        onSubmit={(event) => {
          event.preventDefault()
          void handleSubmit()
        }}
      >
        <label className="agent-form__field">
          <span className="agent-form__label">Prompt (optional)</span>
          <textarea
            className="agent-form__textarea"
            value={prompt}
            onChange={(event) => setPrompt(event.target.value)}
            placeholder="Describe the task for the agent…"
            rows={4}
            data-autofocus
          />
        </label>
        <label className="agent-form__field">
          <span className="agent-form__label">Name (optional)</span>
          <input
            className="agent-form__input"
            value={name}
            onChange={(event) => setName(event.target.value)}
            placeholder="agent-name"
          />
        </label>
        {error ? <p className="agent-form__error">{error}</p> : null}
      </form>
    </Dialog>
  )
}
