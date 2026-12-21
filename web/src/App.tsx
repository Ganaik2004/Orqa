import { TopBar } from './components/layout/TopBar'
import { LoginScreen } from './components/auth/LoginScreen'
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

  if (!authed) {
    return (
      <div className="app">
        <TopBar loginStatus={status === 'unreachable' ? 'daemon unreachable' : undefined} />
        <LoginScreen onSuccess={onLoginSuccess} />
      </div>
    )
  }

  return (
    <div className="app">
      <TopBar />
      <div className="app__body">
        <aside className="app__sidebar">
          <p className="app__sidebar-title">Projects</p>
        </aside>
        <main className="app__content">content</main>
      </div>
    </div>
  )
}

export default App
