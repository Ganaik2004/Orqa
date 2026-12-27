import { useState } from 'react'
import { useServerStore } from '../../store/store'
import { setProjectHidden } from '../../api/client'
import { ApiError } from '../../api/errors'
import './HiddenProjectsSetting.css'

// The recovery half of the hide feature: list hidden projects and let the
// user bring one back. Hiding happens on the project page; this is where you
// come to undo it.
export function HiddenProjectsSetting() {
  const projects = useServerStore((s) => s.projects)
  const load = useServerStore((s) => s.load)
  const [busyId, setBusyId] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  const hidden = projects.filter((p) => p.hidden)

  const handleUnhide = async (id: string) => {
    setBusyId(id)
    setError(null)
    try {
      await setProjectHidden(id, false)
      await load()
    } catch (err) {
      setError(err instanceof ApiError && err.detail ? err.detail : 'Could not unhide the project.')
    } finally {
      setBusyId(null)
    }
  }

  return (
    <section className="hidden-projects">
      <h2 className="hidden-projects__heading">Hidden projects</h2>
      <p className="hidden-projects__description">
        Projects you have hidden. Unhide one to bring it back to the sidebar.
      </p>
      {hidden.length === 0 && <p className="app__content-note">No hidden projects.</p>}
      <ul className="hidden-projects__list">
        {hidden.map((p) => (
          <li key={p.id} className="hidden-projects__item">
            <span className="hidden-projects__name">{p.name}</span>
            <button
              type="button"
              className="hidden-projects__action"
              disabled={busyId === p.id}
              onClick={() => void handleUnhide(p.id)}
            >
              {busyId === p.id ? 'Unhiding…' : 'Unhide'}
            </button>
          </li>
        ))}
      </ul>
      {error ? <p className="hidden-projects__error">{error}</p> : null}
    </section>
  )
}
