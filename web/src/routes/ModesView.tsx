import { useEffect, useState } from 'react'
import { deleteMode, listModes, resetMode } from '../api/client'
import { ApiError } from '../api/errors'
import type { Mode } from '../api/types'
import { ModeDialog } from '../components/dialogs/ModeDialog'
import { ConfirmDialog } from '../components/ui/ConfirmDialog'
import './ModesView.css'

// The three built-in modes are the only ones with a default to "reset" back
// to. A custom mode has no default, so the Reset button is not offered for it
// (the daemon would refuse anyway — this just avoids a doomed click).
const STARTER_NAMES = new Set(['coding', 'planning', 'review'])

export function ModesView() {
  const [modes, setModes] = useState<Mode[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [dialogOpen, setDialogOpen] = useState(false)
  const [editing, setEditing] = useState<Mode | null>(null)
  const [deleteTarget, setDeleteTarget] = useState<Mode | null>(null)
  const [resetTarget, setResetTarget] = useState<Mode | null>(null)
  const [busy, setBusy] = useState(false)
  const [actionError, setActionError] = useState<string | null>(null)

  const refresh = async () => {
    try {
      setModes(await listModes())
      setError(null)
    } catch {
      setError('Could not load modes. Is the daemon running?')
    }
  }

  // The initial load uses the cancelled-flag pattern: state changes happen in
  // a promise callback (not synchronously in the effect body), so a late
  // answer can never write to an unmounted screen.
  useEffect(() => {
    let cancelled = false
    listModes()
      .then((ms) => {
        if (!cancelled) {
          setModes(ms)
          setError(null)
        }
      })
      .catch(() => {
        if (!cancelled) setError('Could not load modes. Is the daemon running?')
      })
      .finally(() => {
        if (!cancelled) setLoading(false)
      })
    return () => {
      cancelled = true
    }
  }, [])

  const handleDelete = async () => {
    if (!deleteTarget) return
    setBusy(true)
    setActionError(null)
    try {
      await deleteMode(deleteTarget.id)
      setDeleteTarget(null)
      await refresh()
    } catch (err) {
      setActionError(err instanceof ApiError && err.detail ? err.detail : 'Could not delete the mode.')
    } finally {
      setBusy(false)
    }
  }

  const handleReset = async () => {
    if (!resetTarget) return
    setBusy(true)
    setActionError(null)
    try {
      await resetMode(resetTarget.id)
      setResetTarget(null)
      await refresh()
    } catch (err) {
      setActionError(err instanceof ApiError && err.detail ? err.detail : 'Could not reset the mode.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="modes-view">
      <div className="modes-view__header">
        <h1 className="modes-view__title">Modes</h1>
        <button type="button" className="modes-view__new" onClick={() => setDialogOpen(true)}>
          New mode
        </button>
      </div>
      {loading && <p className="app__content-note">Loading…</p>}
      {error && <p className="modes-view__error">{error}</p>}
      {!loading && !error && modes.length === 0 && <p className="app__content-note">No modes yet.</p>}
      <ul className="modes-view__list">
        {modes.map((m) => (
          <li key={m.id} className="modes-view__item">
            <div className="modes-view__item-name">{m.name}</div>
            <div className="modes-view__item-cli">{m.cli}</div>
            <div className="modes-view__item-actions">
              <button
                type="button"
                className="modes-view__action"
                onClick={() => {
                  setActionError(null)
                  setEditing(m)
                }}
              >
                Edit
              </button>
              {STARTER_NAMES.has(m.name) ? (
                <button
                  type="button"
                  className="modes-view__action"
                  onClick={() => {
                    setActionError(null)
                    setResetTarget(m)
                  }}
                >
                  Reset
                </button>
              ) : null}
              <button
                type="button"
                className="modes-view__action modes-view__action--danger"
                onClick={() => {
                  setActionError(null)
                  setDeleteTarget(m)
                }}
              >
                Delete
              </button>
            </div>
          </li>
        ))}
      </ul>
      {dialogOpen ? (
        <ModeDialog open onClose={() => setDialogOpen(false)} onSaved={() => { setDialogOpen(false); void refresh() }} />
      ) : null}
      {editing ? (
        <ModeDialog open mode={editing} onClose={() => setEditing(null)} onSaved={() => { setEditing(null); void refresh() }} />
      ) : null}
      <ConfirmDialog
        open={deleteTarget !== null}
        title="Delete mode"
        message={`Delete "${deleteTarget?.name}"?`}
        confirmLabel="Delete mode"
        danger
        busy={busy}
        error={actionError}
        onConfirm={() => void handleDelete()}
        onCancel={() => setDeleteTarget(null)}
      />
      <ConfirmDialog
        open={resetTarget !== null}
        title="Reset mode"
        message={`Restore the default instructions for "${resetTarget?.name}"? Your edits will be replaced.`}
        confirmLabel="Reset mode"
        busy={busy}
        error={actionError}
        onConfirm={() => void handleReset()}
        onCancel={() => setResetTarget(null)}
      />
    </div>
  )
}
