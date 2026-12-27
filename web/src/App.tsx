import { useEffect } from 'react'
import { TopBar } from './components/layout/TopBar'
import { LoginScreen } from './components/auth/LoginScreen'
import { DaemonUnreachable } from './components/auth/DaemonUnreachable'
import { Workspace } from './routes/Workspace'
import { useAuth } from './hooks/useAuth'
import { useThemeStore } from './store/theme'
import './App.css'

function App() {
  const { status, authed, loading, onLoginSuccess } = useAuth()
  const theme = useThemeStore((s) => s.theme)

  // The theme is a personal taste that lives in the browser, never the daemon.
  // We apply it to <html> as a data-attribute so every CSS token flips at once.
  useEffect(() => {
    document.documentElement.dataset.theme = theme
  }, [theme])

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
