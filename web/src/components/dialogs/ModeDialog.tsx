import { useId, useState } from 'react'
import { addMode, editMode } from '../../api/client'
import { ApiError } from '../../api/errors'
import type { Mode } from '../../api/types'
import { Dialog } from '../ui/Dialog'
import '../ui/Dialog.css'
import './ModeDialog.css'

interface ModeDialogProps {
  open: boolean
  mode?: Mode // undefined = create a new mode, given = edit that mode
  onClose: () => void
  onSaved: () => void
}

// One dialog for both create and edit. The `cli` is fixed to "command-code"
// for now — it is the only supported agent CLI until P11 adds more, so a
// picker would be a lie. The daemon validates the rest (name length, context
// length, duplicate names) and its `detail` reaches the user.
export function ModeDialog({ open, mode, onClose, onSaved }: ModeDialogProps) {
  const formId = useId()
  const isEdit = mode !== undefined
  const [name, setName] = useState(mode?.name ?? '')
  const [context, setContext] = useState(mode?.context ?? '')
  const [model, setModel] = useState(mode?.model ?? '')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const handleSubmit = async () => {
    if (!name.trim()) {
      setError('Name is required.')
      return
    }
    if (!context.trim()) {
      setError('Context is required.')
      return
    }
    setBusy(true)
    setError(null)
    const input = {
      name: name.trim(),
      cli: 'command-code',
      context: context.trim(),
      model: model.trim() || undefined,
    }
    try {
      if (isEdit) await editMode(mode.id, input)
      else await addMode(input)
      onSaved()
    } catch (err) {
      if (err instanceof ApiError && err.detail) setError(err.detail)
      else setError(isEdit ? 'Could not save the mode. Is the daemon running?' : 'Could not create the mode. Is the daemon running?')
    } finally {
      setBusy(false)
    }
  }

  return (
    <Dialog
      open={open}
      title={isEdit ? 'Edit mode' : 'New mode'}
      onClose={onClose}
      footer={
        <>
          <button type="button" className="btn" disabled={busy} onClick={onClose}>
            Cancel
          </button>
          <button type="submit" form={formId} className="btn btn--primary" disabled={busy}>
            {busy ? 'Saving…' : 'Save'}
          </button>
        </>
      }
    >
      <form
        id={formId}
        aria-label={isEdit ? 'Edit mode' : 'New mode'}
        className="mode-form"
        onSubmit={(event) => {
          event.preventDefault()
          void handleSubmit()
        }}
      >
        <label className="mode-form__field">
          <span className="mode-form__label">Name</span>
          <input
            className="mode-form__input"
            value={name}
            onChange={(event) => setName(event.target.value)}
            placeholder="coding"
            data-autofocus
          />
        </label>
        <label className="mode-form__field">
          <span className="mode-form__label">Context</span>
          <textarea
            className="mode-form__textarea"
            value={context}
            onChange={(event) => setContext(event.target.value)}
            placeholder="The instructions that shape this mode…"
            rows={5}
          />
        </label>
        <label className="mode-form__field">
          <span className="mode-form__label">Model (optional)</span>
          <input
            className="mode-form__input"
            value={model}
            onChange={(event) => setModel(event.target.value)}
            placeholder="model-name"
          />
        </label>
        {error ? <p className="mode-form__error">{error}</p> : null}
      </form>
    </Dialog>
  )
}
