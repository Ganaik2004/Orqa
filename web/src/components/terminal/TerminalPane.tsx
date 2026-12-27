import { useEffect, useRef } from 'react'
import { FitAddon } from '@xterm/addon-fit'
import { Unicode11Addon } from '@xterm/addon-unicode11'
import { Terminal } from '@xterm/xterm'
import '@xterm/xterm/css/xterm.css'
import './TerminalPane.css'

// Module 7: a real terminal emulator, mounted in React the safe way.
// No socket yet — module 9 wires the bytes. The rules that matter now:
// 1. The Terminal object lives in a ref, NOT in React state — React must
//    never re-render or compare it.
// 2. It is built once on mount and disposed once on unmount — the effect's
//    cleanup is the terminal's funeral, and nothing else may touch it.
// 3. The size belongs to the DOM: FitAddon measures the host, and a
//    ResizeObserver re-fits whenever the page gives us more or less room.

interface TerminalPaneProps {
  greeting?: string
}

export function TerminalPane({ greeting = '' }: TerminalPaneProps) {
  const hostRef = useRef<HTMLDivElement | null>(null)
  const termRef = useRef<Terminal | null>(null)

  useEffect(() => {
    const host = hostRef.current
    if (!host) return undefined

    const term = new Terminal({
      cursorBlink: true,
      fontSize: 14,
      fontFamily: 'monospace',
      scrollback: 10000,
      theme: { background: '#0f0f0f', foreground: '#e5e5e5' },
    })
    termRef.current = term

    const fit = new FitAddon()
    term.loadAddon(fit)
    term.loadAddon(new Unicode11Addon())
    if (term.unicode) {
      term.unicode.activeVersion = '11'
    }

    term.open(host)
    if (greeting) term.write(greeting)
    try {
      fit.fit()
    } catch {
      // a zero-size host on the first paint is fine; the observer re-fits
    }

    const observer = new ResizeObserver(() => {
      try {
        fit.fit()
      } catch {
        // same as above
      }
    })
    observer.observe(host)

    return () => {
      observer.disconnect()
      term.dispose()
      termRef.current = null
    }
  }, [greeting])

  return <div ref={hostRef} className="terminal-pane__host" />
}
