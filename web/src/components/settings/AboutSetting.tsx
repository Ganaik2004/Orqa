import { useEffect, useState } from 'react'
import { getHealth } from '../../api/client'
import './AboutSetting.css'

// Version and port come from the daemon's auth-exempt /health route. The
// cancelled-flag pattern keeps a late answer from writing after unmount.
export function AboutSetting() {
  const [version, setVersion] = useState<string | null>(null)
  const [port, setPort] = useState<number | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let cancelled = false
    getHealth()
      .then((health) => {
        if (!cancelled) {
          setVersion(health.version)
          setPort(health.port)
        }
      })
      .catch(() => {
        if (!cancelled) setError('Could not reach the daemon.')
      })
    return () => {
      cancelled = true
    }
  }, [])

  return (
    <section className="about-setting">
      <h2 className="about-setting__heading">About</h2>
      <p className="about-setting__description">
        orqa is a local tool that runs several AI coding agents in parallel, each in its own git
        worktree and terminal session.
      </p>
      <dl className="about-setting__facts">
        <dt>Version</dt>
        <dd>{version ?? '…'}</dd>
        <dt>Daemon port</dt>
        <dd>{port ?? '…'}</dd>
      </dl>
      {error ? <p className="about-setting__error">{error}</p> : null}
    </section>
  )
}
