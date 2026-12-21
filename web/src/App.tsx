import { TopBar } from './components/layout/TopBar'
import './App.css'

function App() {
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