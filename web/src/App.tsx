import { TopBar } from './components/layout/TopBar'
import { LoginScreen } from './components/auth/LoginScreen'
import { DaemonUnreachable } from './components/auth/DaemonUnreachable'
import { Workspace } from './routes/Workspace'
import { useAuth } from './hooks/useAuth'
import './App.css'

function App() {
  const { status, authed, loading, onLoginSuccess } = useAuth()

  if (loading) {
    return (
      <div className="app">
        <TopBar />
      </div>
    )
  }

  // Daemon unreachable is its own screen, NOT the login screen: the session
  // may be perfectly valid — we just cannot ask. useAuth keeps retrying with
  // backoff, and the screen swaps itself out the moment the daemon answers.
  if (status === 'unreachable') {
    return (
      <div className="app">
        <TopBar loginStatus="● reconnecting…" />
        <DaemonUnreachable />
      </div>
    )
  }

  if (!authed) {
    return (
      <div className="app">
        <TopBar />
        <LoginScreen onSuccess={onLoginSuccess} />
      </div>
    )
  }

  return <Workspace />
}

export default App
