import { useId, useState } from 'react'
import { createWorktree } from '../../api/client'
import { ApiError } from '../../api/errors'
import { Dialog } from '../ui/Dialog'
import '../ui/Dialog.css'
import './NewWorktreeDialog.css'

interface NewWorktreeDialogProps {
  open: boolean
  projectId: string
  onClose: () => void
  onCreated: () => void
}

// Create a worktree inside the project the user is already viewing. Only the
// projectId is required; name, branch and prompt are optional (the daemon
// derives a branch when none is given). Errors surface the daemon's detail.
export function NewWorktreeDialog({ open, projectId, onClose, onCreated }: NewWorktreeDialogProps) {
  const formId = useId()
  const [name, setName] = useState('')
  const [branch, setBranch] = useState('')
  const [prompt, setPrompt] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const handleSubmit = async () => {
    setBusy(true)
    setError(null)
    try {
      await createWorktree({
        projectId,
        name: name.trim() || undefined,
        branch: branch.trim() || undefined,
        prompt: prompt.trim() || undefined,
      })
      onCreated()
    } catch (err) {
      if (err instanceof ApiError && err.detail) setError(err.detail)
      else setError('Could not create the worktree. Is the daemon running?')
    } finally {
      setBusy(false)
    }
  }

  return (
    <Dialog
      open={open}
      title="New worktree"
      onClose={onClose}
      footer={
        <>
          <button type="button" className="btn" disabled={busy} onClick={onClose}>
            Cancel
          </button>
          <button type="submit" form={formId} className="btn btn--primary" disabled={busy}>
            {busy ? 'Creating…' : 'Create worktree'}
          </button>
        </>
      }
    >
      <form
        id={formId}
        aria-label="New worktree"
        className="worktree-form"
        onSubmit={(event) => {
          event.preventDefault()
          void handleSubmit()
        }}
      >
        <label className="worktree-form__field">
          <span className="worktree-form__label">Name (optional)</span>
          <input
            className="worktree-form__input"
            value={name}
            onChange={(event) => setName(event.target.value)}
            placeholder="feature-name"
            data-autofocus
          />
        </label>
        <label className="worktree-form__field">
          <span className="worktree-form__label">Branch (optional)</span>
          <input
            className="worktree-form__input"
            value={branch}
            onChange={(event) => setBranch(event.target.value)}
            placeholder="my-branch"
          />
        </label>
        <label className="worktree-form__field">
          <span className="worktree-form__label">Prompt (optional)</span>
          <textarea
            className="worktree-form__textarea"
            value={prompt}
            onChange={(event) => setPrompt(event.target.value)}
            placeholder="Describe the task…"
            rows={3}
          />
        </label>
        {error ? <p className="worktree-form__error">{error}</p> : null}
      </form>
    </Dialog>
  )
}
