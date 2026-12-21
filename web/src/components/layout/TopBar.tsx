import './TopBar.css'

interface TopBarProps {
    loginStatus?: string
}

export function TopBar({ loginStatus }: TopBarProps) {
    return (
    <header className="topbar">
        <span className="topbar__brand">orqa</span>
        <span className="topbar__spacer" />
        {loginStatus && <span
className="topbar__status">{loginStatus}</span>}
    </header>
    )
}