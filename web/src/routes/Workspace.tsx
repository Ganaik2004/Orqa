import { Route, Routes } from 'react-router-dom'
import { TopBar } from '../components/layout/TopBar'
import { LeftSidebar } from '../components/layout/LeftSidebar'
import { ProjectView } from './ProjectView'
import { SessionView } from './SessionView'
import { ModesView } from './ModesView'
import { SettingsView } from './SettingsView'
import { statusLabel, useRealtime } from '../hooks/useRealtime'

// The authed layout: the shell (top bar + sidebar) stays mounted for every
// route; only the content area swaps. The URL is the address of the content:
// / -> home, /project/:id -> one project, /session/:id -> one session.
export function Workspace() {
  const connection = useRealtime()
  return (
    <div className="app">
      <TopBar loginStatus={statusLabel(connection)} />
      <div className="app__body">
        <aside className="app__sidebar">
          <p className="app__sidebar-title">Projects</p>
          <LeftSidebar />
        </aside>
        <main className="app__content">
          <Routes>
            <Route
              path="/"
              element={<p className="app__content-note">Select a project from the sidebar.</p>}
            />
            <Route path="/project/:projectId" element={<ProjectView />} />
            <Route path="/session/:sessionId" element={<SessionView />} />
            <Route path="/modes" element={<ModesView />} />
            <Route path="/settings" element={<SettingsView />} />
          </Routes>
        </main>
      </div>
    </div>
  )
}
