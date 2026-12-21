import type { SessionState } from '../../api/types'
import './StatusDot.css'

// One glyph per lifecycle state — ported in spirit from the reference's
// GLYPH table. `working` gets a pulse animation (CSS); the rest are static
// glyphs. One indicator, one place: every screen in later phases reuses it.
const GLYPH: Record<SessionState, string> = {
  not_started: '·',
  working: '●',
  idle: '○',
  waiting_for_human: '!',
  done: '✓',
  exited: '×',
}

interface StatusDotProps {
  state: SessionState
}

export function StatusDot({ state }: StatusDotProps) {
  return (
    <span className={`status-dot status-dot--${state}`} title={state} aria-label={`status: ${state}`}>
      {GLYPH[state]}
    </span>
  )
}
