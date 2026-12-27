import { useId, useState } from 'react'
import { createProject } from '../../api/client'
import { ApiError } from '../../api/errors'
import { Dialog } from '../ui/Dialog'
import '../ui/Dialog.css'
import './NewProjectDialog.css'

interface NewProjectDialogProps {
  open: boolean
  onClose: () => void
  onCreated: () => void
}

// The first browser action: register a folder as a project. Only `path` is
// required (the daemon derives a slug id from the name); name and prefix are
// optional. Errors come straight from the daemon's `detail` field, so the
// user sees "Path does not exist", not a vague "something failed".
export function NewProjectDialog({ open, onClose, onCreated }: NewProjectDialogProps) {
  const formId = useId()
  const [path, setPath] = useState('')
  const [name, setName] = useState('')
  const [prefix, setPrefix] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const handleSubmit = async () => {
    if (!path.trim()) {
      setError('Path is required.')
      return
    }
    setBusy(true)
    setError(null)
    try {
      await createProject({
        path: path.trim(),
        name: name.trim() || undefined,
        prefix: prefix.trim() || undefined,
      })
      onCreated()
    } catch (err) {
      if (err instanceof ApiError && err.detail) setError(err.detail)
      else setError('Could not create the project. Is the daemon running?')
    } finally {
      setBusy(false)
    }
  }

  return (
    <Dialog
      open={open}
      title="New project"
      onClose={onClose}
      footer={
        <>
          <button type="button" className="btn" disabled={busy} onClick={onClose}>
            Cancel
          </button>
          <button type="submit" form={formId} className="btn btn--primary" disabled={busy}>
            {busy ? 'Creating…' : 'Create project'}
          </button>
        </>
      }
    >
      <form
        id={formId}
        aria-label="New project"
        className="project-form"
        onSubmit={(event) => {
          event.preventDefault()
          void handleSubmit()
        }}
      >
        <label className="project-form__field">
          <span className="project-form__label">Path</span>
          <input
            className="project-form__input"
            value={path}
            onChange={(event) => setPath(event.target.value)}
            placeholder="/home/you/projects/my-app"
            data-autofocus
          />
        </label>
        <label className="project-form__field">
          <span className="project-form__label">Name (optional)</span>
          <input
            className="project-form__input"
            value={name}
            onChange={(event) => setName(event.target.value)}
            placeholder="my-app"
          />
        </label>
        <label className="project-form__field">
          <span className="project-form__label">Prefix (optional)</span>
          <input
            className="project-form__input"
            value={prefix}
            onChange={(event) => setPrefix(event.target.value)}
            placeholder="app"
          />
        </label>
        {error ? <p className="project-form__error">{error}</p> : null}
      </form>
    </Dialog>
  )
}
