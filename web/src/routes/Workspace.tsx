import { useEffect, useState } from 'react'
import { Route, Routes } from 'react-router-dom'
import { TopBar } from '../components/layout/TopBar'
import { LeftSidebar } from '../components/layout/LeftSidebar'
import { ProjectView } from './ProjectView'
import { SessionView } from './SessionView'
import { ModesView } from './ModesView'
import { SettingsView } from './SettingsView'
import { OobeFlow } from '../components/onboarding/OobeFlow'
import { getOnboardingDone } from '../api/client'
import { statusLabel, useRealtime } from '../hooks/useRealtime'

// The authed layout: the shell (top bar + sidebar) stays mounted for every
// route; only the content area swaps. The URL is the address of the content:
// / -> home, /project/:id -> one project, /session/:id -> one session.
export function Workspace() {
  const connection = useRealtime()
  const [onboarded, setOnboarded] = useState<boolean | null>(null)

  // Onboarding happens once per machine. The flag lives in the daemon's
  // config.json; on a network error we fail OPEN (show the app) rather than
  // trap a new user behind a wizard they cannot finish.
  useEffect(() => {
    let cancelled = false
    getOnboardingDone()
      .then((r) => {
        if (!cancelled) setOnboarded(r.done)
      })
      .catch(() => {
        if (!cancelled) setOnboarded(true)
      })
    return () => {
      cancelled = true
    }
  }, [])

  if (onboarded === null) {
    return (
      <div className="app">
        <TopBar />
        <p className="app__content-note">Loading…</p>
      </div>
    )
  }

  if (!onboarded) {
    return <OobeFlow onFinished={() => setOnboarded(true)} />
  }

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
