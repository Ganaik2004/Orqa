import { useEffect, useState } from 'react'
import { Link, Route, Routes, useLocation, useNavigate } from 'react-router-dom'
import { Icon, BRAND_SVG } from './lib/icons'
import { useAuth } from './hooks/useAuth'
import { useConnection, type ConnState } from './hooks/useConnection'
import { useApp, sessionOf, worktreesOf } from './store/app'
import { StatusDot } from './components/ui'
import { Dashboard } from './routes/Dashboard'
import { Projects } from './routes/Projects'
import { ProjectDetail } from './routes/ProjectDetail'
import { WorktreeDetail } from './routes/WorktreeDetail'
import { Settings } from './routes/Settings'
import './styles/ref.css'

function TopBar({ theme, onToggleTheme, conn }: { theme: string; onToggleTheme: () => void; conn: ConnState }) {
  const cls =
    conn === 'connected' ? 'conn-connected' : conn === 'disconnected' ? 'conn-disconnected' : 'conn-reconnecting'
  const label =
    conn === 'connected' ? 'Connected' : conn === 'connecting' ? 'Connecting…' : conn === 'reconnecting' ? 'Reconnecting…' : 'Disconnected'
  return (
    <header className="topbar">
      <Link className="brand" to="/">
        {BRAND_SVG}
        <span>Orqa</span>
      </Link>
      <div className="top-right">
        <span className={`conn-pill ${cls}`}>
          <span className="dot" />
          <span className="clabel">{label}</span>
        </span>
        <button type="button" className="iconbtn" onClick={onToggleTheme} aria-label="Toggle theme">
          <Icon name={theme === 'dark' ? 'moon' : 'sun'} />
        </button>
        <Link className="iconbtn" to="/settings" aria-label="Settings" title="Settings">
          <Icon name="settings" />
        </Link>
      </div>
    </header>
  )
}

function Sidebar() {
  const projects = useApp((s) => s.projects)
  const worktrees = useApp((s) => s.worktrees)
  const sessions = useApp((s) => s.sessions)
  const location = useLocation()

  return (
    <nav className="sidebar" aria-label="Primary">
      <Link className={`navlink${location.pathname === '/' ? ' active' : ''}`} to="/">
        <Icon name="dashboard" />
        <span className="side-label">Dashboard</span>
      </Link>
      <Link className={`navlink${location.pathname.startsWith('/projects') ? ' active' : ''}`} to="/projects">
        <Icon name="folderGit" />
        <span className="side-label">Projects</span>
      </Link>
      <Link className={`navlink${location.pathname === '/settings' ? ' active' : ''}`} to="/settings">
        <Icon name="settings" />
        <span className="side-label">Settings</span>
      </Link>
      <div className="side-h">Projects</div>
      {projects.length === 0 && <div className="tree-wt muted cap" style={{ cursor: 'default' }}>No projects yet</div>}
      {projects.map((p) => {
        const wts = worktreesOf(worktrees, p.id)
        return (
          <div key={p.id}>
            <div className="tree-proj" title={p.name}>
              <span className="chev">
                <Icon name="chevD" />
              </span>
              <Icon name="folder" />
              <span className="pname">{p.name}</span>
            </div>
            <div className="tree-wts">
              {wts.length === 0 && <div className="tree-wt muted cap" style={{ cursor: 'default' }}>No worktrees</div>}
              {wts.map((w) => {
                const s = sessionOf(sessions, w.id)
                const st = s ? s.status : 'not_started'
                const active = location.pathname === `/worktrees/${w.id}`
                return (
                  <Link key={w.id} className={`tree-wt${active ? ' active' : ''}`} to={`/worktrees/${w.id}`} title={`${p.name} / ${w.name || w.branch}`}>
                    <StatusDot status={st} />
                    <span className="tname">{w.name || w.branch}</span>
                  </Link>
                )
              })}
            </div>
          </div>
        )
      })}
    </nav>
  )
}

function LoginScreen({ onLogin }: { onLogin: (code: string) => Promise<void> }) {
  const [code, setCode] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  return (
    <div className="fullstate">
      <div className="fs-card">
        <div className="fs-ic">{BRAND_SVG}</div>
        <h1>Sign in to Orqa</h1>
        <p>
          Open a terminal and run <span className="mono">orqa auth login</span>. It prints a one-time code — type it here.
        </p>
        <input
          className="input mono"
          placeholder="one-time code"
          value={code}
          onChange={(e) => setCode(e.target.value)}
          onKeyDown={async (e) => {
            if (e.key === 'Enter' && code.trim()) {
              setBusy(true)
              setError(null)
              try {
                await onLogin(code.trim())
              } catch {
                setError('That code did not work — run `orqa auth login` again.')
              } finally {
                setBusy(false)
              }
            }
          }}
        />
        {error && <p style={{ color: 'var(--danger)' }}>{error}</p>}
        <button
          type="button"
          className="btn btn-pri"
          disabled={busy || !code.trim()}
          onClick={async () => {
            setBusy(true)
            setError(null)
            try {
              await onLogin(code.trim())
            } catch {
              setError('That code did not work — run `orqa auth login` again.')
            } finally {
              setBusy(false)
            }
          }}
        >
          Sign in
        </button>
      </div>
    </div>
  )
}

function DaemonUnreachable({ onRetry }: { onRetry: () => void }) {
  return (
    <div className="fullstate">
      <div className="fs-card">
        <div className="fs-ic" style={{ color: 'var(--warning)' }}>
          <Icon name="wifiOff" className="xl" />
        </div>
        <h1>Daemon unreachable</h1>
        <p>Orqa cannot reach the local daemon. Start it with `orqa daemon run`, then retry.</p>
        <button type="button" className="btn btn-pri" onClick={onRetry}>
          <Icon name="refresh" /> <span>Retry</span>
        </button>
      </div>
    </div>
  )
}

function NotFound() {
  const navigate = useNavigate()
  return (
    <div className="fullstate">
      <div className="fs-card">
        <div className="fs-ic">
          <Icon name="search" className="xl" />
        </div>
        <h1>404 — page not found</h1>
        <button type="button" className="btn btn-pri" onClick={() => navigate('/')}>
          <Icon name="arrowL" /> <span>Back to Dashboard</span>
        </button>
      </div>
    </div>
  )
}

export default function App() {
  const { status, login, retry } = useAuth()
  const hydrate = useApp((s) => s.hydrate)
  const conn = useConnection(status === 'authed')
  const [theme, setTheme] = useState(() => localStorage.getItem('orqa.theme') || 'dark')

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme)
    localStorage.setItem('orqa.theme', theme)
  }, [theme])

  useEffect(() => {
    if (status === 'authed') void hydrate()
  }, [status, hydrate])

  if (status === 'loading') return <div className="app" />
  if (status === 'unreachable') {
    return (
      <div className="app">
        <TopBar theme={theme} onToggleTheme={() => setTheme(theme === 'dark' ? 'light' : 'dark')} conn={conn} />
        <DaemonUnreachable onRetry={retry} />
      </div>
    )
  }
  if (status === 'unauthenticated') {
    return (
      <div className="app">
        <TopBar theme={theme} onToggleTheme={() => setTheme(theme === 'dark' ? 'light' : 'dark')} conn={conn} />
        <LoginScreen onLogin={login} />
      </div>
    )
  }

  return (
    <div className="app">
      <TopBar theme={theme} onToggleTheme={() => setTheme(theme === 'dark' ? 'light' : 'dark')} conn={conn} />
      <Sidebar />
      <main id="main">
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/projects" element={<Projects />} />
          <Route path="/projects/:projectId" element={<ProjectDetail />} />
          <Route path="/worktrees/:worktreeId" element={<WorktreeDetail />} />
          <Route path="/settings" element={<Settings />} />
          <Route path="*" element={<NotFound />} />
        </Routes>
      </main>
    </div>
  )
}
