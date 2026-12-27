import { Link } from 'react-router-dom'
import './TopBar.css'

interface TopBarProps {
    loginStatus?: string
}

export function TopBar({ loginStatus }: TopBarProps) {
    return (
    <header className="topbar">
        <span className="topbar__brand">orqa</span>
        <Link className="topbar__nav" to="/modes">Modes</Link>
        <Link className="topbar__nav" to="/settings">Settings</Link>
        <span className="topbar__spacer" />
        {loginStatus && <span
className="topbar__status">{loginStatus}</span>}
    </header>
    )
}