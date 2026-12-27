import { useEffect, useRef } from 'react'
import { FitAddon } from '@xterm/addon-fit'
import { Unicode11Addon } from '@xterm/addon-unicode11'
import { Terminal } from '@xterm/xterm'
import type { WsClient } from '../../api/ws'
import type { SessionState } from '../../api/types'
import '@xterm/xterm/css/xterm.css'
import './TerminalPane.css'

// The states a live view can attach to. A not_started session has no tmux
// pane yet, and a done/exited one has nothing left — opening would only
// earn an honest refusal. The overlays for those cases arrive in M11.
const ATTACHABLE_STATES: SessionState[] = ['working', 'idle', 'waiting_for_human']

// xterm.js answers terminal capability queries (DA1, DA2, DSR) by itself.
// Those answers are machine talk BETWEEN terminals — forwarding them would
// type garbage into the shell's input. Real keystrokes never match these
// four shapes. The ESC byte lives in a constant so the patterns stay
// readable without control characters in regex literals.
const ESC = '\u001b'
const AUTO_RESPONSES: RegExp[] = [
  new RegExp(`^${ESC}\\[\\?[\\d;]+c$`),
  new RegExp(`^${ESC}\\[>[\\d;]+c$`),
  new RegExp(`^${ESC}\\[\\d+;\\d+R$`),
  new RegExp(`^${ESC}\\[0n$`),
]

function isXtermAutoResponse(data: string): boolean {
  return AUTO_RESPONSES.some((pattern) => pattern.test(data))
}

interface TerminalPaneProps {
  sessionId: string
  sessionState: SessionState
  client: WsClient
}

export function TerminalPane({ sessionId, sessionState, client }: TerminalPaneProps) {
  const hostRef = useRef<HTMLDivElement | null>(null)
  const termRef = useRef<Terminal | null>(null)
  // The state at MOUNT time decides whether to open. Later state changes
  // must NOT remount the terminal (the remount-churn rule), so the state is
  // read through a ref, never through the effect's dependency list. The ref
  // is synced in an effect — refs are touched outside render, never during.
  const stateRef = useRef(sessionState)
  useEffect(() => {
    stateRef.current = sessionState
  }, [sessionState])

  useEffect(() => {
    const host = hostRef.current
    if (!host) return undefined

    const term = new Terminal({
      cursorBlink: true,
      fontSize: 14,
      fontFamily: 'monospace',
      scrollback: 10000,
      // xterm 6 requires this opt-in before any "proposed" API — including
      // the `unicode` object the Unicode11Addon activates. Without it the
      // addon throws at load, which the unit-test fake happily masked.
      allowProposedApi: true,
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

    // Subscribe BEFORE opening: tmux repaints the screen into the new
    // client, and the first chunks must find a listener already waiting.
    const offOutput = client.on('session:output', (message) => {
      if (message.type === 'session:output' && message.sessionId === sessionId && termRef.current) {
        // Straight into the terminal — never through React state. State's
        // equality checks would drop repeated chunks and merge same-tick
        // chunks, corrupting a live stream.
        termRef.current.write(String(message.chunk ?? ''))
      }
    })

    // Keystrokes: filter xterm's automatic machine answers, then send.
    const dataDisposable = term.onData((data) => {
      if (isXtermAutoResponse(data)) return
      client.sendSessionInput(sessionId, data)
    })

    // Resize: fit.fit() fires term.onResize synchronously when the size
    // actually changes, so onResize is the single source of truth for the
    // resize RPC — nothing else ever sends session:resize. Guarded by
    // `opened`: the first fit during mount must not send a resize before
    // the open went out.
    let opened = false
    const offResize = term.onResize(({ cols, rows }) => {
      if (opened) client.sendSessionResize(sessionId, cols, rows)
    })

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

    // Open AFTER the listener exists — the ordering rule.
    if (ATTACHABLE_STATES.includes(stateRef.current)) {
      client.sendSessionOpen(sessionId, term.cols, term.rows)
      opened = true
    }

    // Reconnect: every transition to online re-opens the view. This one
    // rule covers every case: already-online at mount means no transition
    // fires and the mount's open stands; connecting at mount means the
    // mount's open was dropped silently and the first online opens; a
    // drop-and-heal resets the terminal and asks tmux for a fresh repaint.
    // A duplicate open is harmless by design — the daemon's open handler
    // replaces stale streams (the module 6 rule).
    const offStatus = client.onStatus((status) => {
      if (status === 'online' && termRef.current && ATTACHABLE_STATES.includes(stateRef.current)) {
        termRef.current.reset()
        client.sendSessionOpen(sessionId, termRef.current.cols, termRef.current.rows)
        opened = true
      }
    })

    return () => {
      observer.disconnect()
      offOutput()
      offStatus()
      offResize.dispose()
      dataDisposable.dispose()
      client.sendSessionClose(sessionId)
      term.dispose()
      termRef.current = null
    }
  }, [sessionId, client])

  return <div ref={hostRef} className="terminal-pane__host" />
}
