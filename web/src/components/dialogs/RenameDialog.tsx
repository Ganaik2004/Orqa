import { useId, useState } from 'react'
import { Dialog } from '../ui/Dialog'
import '../ui/Dialog.css'
import './RenameDialog.css'

interface RenameDialogProps {
  open: boolean
  title: string
  label: string
  initialName: string
  busy: boolean
  error: string | null
  onSave: (name: string) => void
  onCancel: () => void
}

// A reusable one-field dialog: collect a new name and hand it back. The
// parent owns the mutation (rename), its busy state, and its error; this
// component only collects and trims the name.
export function RenameDialog({
  open,
  title,
  label,
  initialName,
  busy,
  error,
  onSave,
  onCancel,
}: RenameDialogProps) {
  const formId = useId()
  const [name, setName] = useState(initialName)
  const [required, setRequired] = useState<string | null>(null)

  const handleSubmit = () => {
    if (!name.trim()) {
      setRequired('Name is required.')
      return
    }
    onSave(name.trim())
  }

  return (
    <Dialog
      open={open}
      title={title}
      onClose={onCancel}
      footer={
        <>
          <button type="button" className="btn" disabled={busy} onClick={onCancel}>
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
        aria-label={title}
        className="rename-form"
        onSubmit={(event) => {
          event.preventDefault()
          handleSubmit()
        }}
      >
        <label className="rename-form__field">
          <span className="rename-form__label">{label}</span>
          <input
            className="rename-form__input"
            value={name}
            onChange={(event) => setName(event.target.value)}
            data-autofocus
          />
        </label>
        {required ? <p className="rename-form__error">{required}</p> : null}
        {error ? <p className="rename-form__error">{error}</p> : null}
      </form>
    </Dialog>
  )
}
