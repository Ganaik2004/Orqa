import './LoginScreen.css'

// Shown while /api/auth/check cannot be answered (daemon asleep, proxy down).
// Deliberately NOT the LoginScreen: the session may be perfectly valid, and
// useAuth keeps retrying with backoff until it can tell. Once the daemon
// answers, this screen swaps itself out — no reload needed.
export function DaemonUnreachable() {
  return (
    <div className="login-screen" role="status" data-testid="daemon-unreachable">
      <div className="login-card">
        <div className="login-card__brand">orqa</div>
        <p className="login-card__hint">Cannot reach the orqa daemon — retrying…</p>
        <p className="login-card__hint">
          Check that the daemon is running. Start it with <code>orqa daemon start</code>.
        </p>
      </div>
    </div>
  )
}
