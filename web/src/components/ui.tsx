// Shared UI primitives — match the reference's class names exactly.
import { useEffect, useState, type MouseEvent, type ReactNode } from 'react'
import { Icon, Spinner } from '../lib/icons'
import { absTime, copyText, middleTrunc, relTime } from '../lib/format'

export function Button({
  children,
  variant = 'sec',
  size,
  icon,
  pending,
  disabled,
  onClick,
  title,
  className = '',
}: {
  children?: ReactNode
  variant?: 'pri' | 'sec' | 'ghost' | 'danger' | 'danger-o'
  size?: 'sm' | 'xs'
  icon?: string
  pending?: boolean
  disabled?: boolean
  onClick?: (e: MouseEvent) => void
  title?: string
  className?: string
}) {
  const cls = `btn btn-${variant}${size ? ` btn-${size}` : ''} ${className}`.trim()
  return (
    <button type="button" className={cls} onClick={onClick} disabled={disabled || pending} title={title}>
      {pending ? <Spinner /> : icon ? <Icon name={icon} /> : null}
      {children != null && <span>{children}</span>}
    </button>
  )
}

const STATUS_LABEL: Record<string, string> = {
  working: 'Working',
  waiting_for_human: 'Needs you',
  idle: 'Idle',
  done: 'Done',
  exited: 'Exited',
  not_started: 'Starting…',
}

export function StatusPill({ status }: { status: string }) {
  const pulse = status === 'working' || status === 'waiting_for_human'
  return (
    <span className={`pill st-${status}`}>
      <span className={`dot${pulse ? ' pulse' : ''}`} />
      {STATUS_LABEL[status] || status}
    </span>
  )
}

export function StatusDot({ status }: { status: string }) {
  return <span className={`sdot st-${status}`} title={STATUS_LABEL[status] || status} />
}

export function Chip({ text, accent, icon = 'branch', tip }: { text: string; accent?: boolean; icon?: string; tip?: string }) {
  return (
    <span className={`chip${accent ? ' accent' : ''}`} title={tip || text}>
      <Icon name={icon} />
      <span className="trunc">{middleTrunc(text, 26)}</span>
    </span>
  )
}

export function TimeEl({ ts, className = '' }: { ts: string; className?: string }) {
  const [, setNow] = useState(Date.now())
  useEffect(() => {
    const t = setInterval(() => setNow(Date.now()), 30000)
    return () => clearInterval(t)
  }, [])
  return (
    <time className={className} title={absTime(ts)}>
      {relTime(ts)}
    </time>
  )
}

export function CopyPath({ path }: { path: string }) {
  const [copied, setCopied] = useState(false)
  return (
    <span className="copypath">
      <span className="p" title={path}>
        {path}
      </span>
      <button
        type="button"
        className={`copybtn${copied ? ' copied' : ''}`}
        onClick={async () => {
          await copyText(path)
          setCopied(true)
          setTimeout(() => setCopied(false), 1600)
        }}
        aria-label="Copy path"
      >
        <Icon name="copy" /> {copied ? 'Copied ✓' : 'Copy'}
      </button>
    </span>
  )
}

export function EmptyState({ icon, title, hint, children }: { icon: string; title: string; hint: string; children?: ReactNode }) {
  return (
    <div className="empty">
      <div className="eic">
        <Icon name={icon} className="xl" />
      </div>
      <h3>{title}</h3>
      <p>{hint}</p>
      {children}
    </div>
  )
}

export function ErrorBanner({ message, onRetry }: { message: string; onRetry: () => void }) {
  return (
    <div className="banner err" role="alert">
      <Icon name="alert" />
      <span className="btxt">{message}</span>
      <span className="bacts">
        <button type="button" className="btn btn-sec btn-sm" onClick={onRetry}>
          <Icon name="refresh" /> <span>Retry</span>
        </button>
      </span>
    </div>
  )
}

