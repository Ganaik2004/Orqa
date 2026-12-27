import { useEffect, useId, useRef, type ReactNode } from 'react'
import { createPortal } from 'react-dom'
import './Dialog.css'

// The stack of close-functions of every currently open dialog. Escape only
// reaches the TOPMOST dialog: one key press must never close a dialog and
// the one behind it (e.g. a ConfirmDialog stacked on a form dialog).
const openDialogs: (() => void)[] = []

interface DialogProps {
  open: boolean
  title: string
  onClose: () => void
  children: ReactNode
  footer?: ReactNode
}

export function Dialog({ open, title, onClose, children, footer }: DialogProps) {
  // A per-instance id so aria-labelledby never collides when two dialogs are
  // open at once — a hardcoded id would break both accessible names.
  const titleId = useId()
  const cardRef = useRef<HTMLDivElement>(null)
  const overlayRef = useRef<HTMLDivElement>(null)

  // Keep the latest onClose in a ref: callers pass a new inline arrow on
  // every render, and the keydown listener below must not depend on it.
  // Written in an effect (not during render) — the React Compiler rule.
  const onCloseRef = useRef(onClose)
  useEffect(() => {
    onCloseRef.current = onClose
  })

  // Escape + focus trap, attached only while open.
  useEffect(() => {
    if (!open) return undefined

    const closeFn = () => onCloseRef.current()
    openDialogs.push(closeFn)

    const handleKeyDown = (event: KeyboardEvent) => {
      // Only the topmost dialog answers keys.
      if (openDialogs[openDialogs.length - 1] !== closeFn) return

      if (event.key === 'Escape') {
        event.stopPropagation()
        closeFn()
        return
      }

      if (event.key === 'Tab' && cardRef.current) {
        const focusables = Array.from(
          cardRef.current.querySelectorAll<HTMLElement>(
            'button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])',
          ),
        ).filter((el) => !el.hasAttribute('disabled'))
        if (focusables.length === 0) return
        const first = focusables[0]
        const last = focusables[focusables.length - 1]
        if (event.shiftKey && document.activeElement === first) {
          event.preventDefault()
          last.focus()
        } else if (!event.shiftKey && document.activeElement === last) {
          event.preventDefault()
          first.focus()
        }
      }
    }

    document.addEventListener('keydown', handleKeyDown)
    return () => {
      document.removeEventListener('keydown', handleKeyDown)
      const index = openDialogs.indexOf(closeFn)
      if (index !== -1) openDialogs.splice(index, 1)
    }
  }, [open])

  // Remember what was focused before open; give it back on close. This is
  // what makes the dialog feel like a detour, not a one-way trip.
  useEffect(() => {
    if (!open) return undefined
    const before = document.activeElement as HTMLElement | null
    return () => {
      before?.focus()
    }
  }, [open])

  // Auto-focus on open. Priority: an explicit [data-autofocus] element, else
  // the first input, else the card itself. The timeout defers one tick so
  // the portal is in the DOM when we focus it.
  useEffect(() => {
    if (!open) return undefined
    const timer = window.setTimeout(() => {
      const card = cardRef.current
      if (!card) return
      const target =
        card.querySelector<HTMLElement>('[data-autofocus]') ??
        card.querySelector<HTMLElement>('input, select, textarea') ??
        card
      target.focus()
    }, 0)
    return () => window.clearTimeout(timer)
  }, [open])

  if (!open) return null

  return createPortal(
    <div
      ref={overlayRef}
      className="dialog-overlay"
      role="presentation"
      onMouseDown={(event) => {
        if (event.target === overlayRef.current) onClose()
      }}
    >
      <div
        ref={cardRef}
        className="dialog-card"
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        tabIndex={-1}
        onMouseDown={(event) => event.stopPropagation()}
      >
        <div className="dialog-card__header">
          <span id={titleId} className="dialog-card__title">
            {title}
          </span>
          <button type="button" className="dialog-card__close" aria-label="Close dialog" onClick={onClose}>
            ×
          </button>
        </div>
        <div className="dialog-card__body">{children}</div>
        {footer ? <div className="dialog-card__footer">{footer}</div> : null}
      </div>
    </div>,
    document.body,
  )
}
