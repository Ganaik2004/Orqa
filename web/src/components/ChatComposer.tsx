// The composer: Enter sends, Shift+Enter adds a line. Disabled reasons follow
// the reference's composerReason (disconnected / no session / exited / done),
// plus P13's busy rule (no queue until P15): send is blocked while working.
import { useCallback, useRef, useState } from 'react'
import type { KeyboardEvent } from 'react'
import { useConnStore } from '../hooks/useConnection'
import type { AgentStatus } from '../lib/types'
import { Icon } from '../lib/icons'

const BUSY_REASON = 'Agent is working — you can send when this turn ends.'

function hardReasonFor(status: AgentStatus | null, connected: boolean): string {
  if (!connected) return 'Disconnected — actions are disabled while reconnecting'
  if (status === null) return 'No session'
  if (status === 'exited') return 'Agent exited'
  if (status === 'done') return 'Session is done'
  return ''
}

export function ChatComposer({
  sessionStatus,
  sending,
  onSend,
}: {
  sessionStatus: AgentStatus | null
  sending: boolean
  onSend: (text: string) => void | Promise<void>
}) {
  const connected = useConnStore((s) => s.state === 'connected')
  const [value, setValue] = useState('')
  const textareaRef = useRef<HTMLTextAreaElement | null>(null)

  const hardReason = hardReasonFor(sessionStatus, connected)
  const busyReason = !hardReason && sessionStatus === 'working' ? BUSY_REASON : ''
  const hasText = value.trim().length > 0
  const sendReason = hardReason || busyReason || (hasText ? '' : 'Type a message first')
  const sendDisabled = sendReason !== '' || sending
  const hintReason = hardReason || busyReason

  const grow = (el: HTMLTextAreaElement) => {
    el.style.height = 'auto'
    const max = Math.min(window.innerHeight * 0.4, 340)
    el.style.height = `${Math.min(max, el.scrollHeight)}px`
  }

  const submit = useCallback(async () => {
    if (sendDisabled) return
    const text = value.trim()
    if (!text) return
    setValue('')
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto'
      textareaRef.current.focus()
    }
    await onSend(text)
  }, [onSend, sendDisabled, value])

  const onKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key !== 'Enter' || e.shiftKey || e.nativeEvent.isComposing) return
    e.preventDefault()
    void submit()
  }

  return (
    <div className="composer">
      <div className="composer-inner">
        <div className="cbox-outer">
          <div className="cinput-box">
            <textarea
              ref={textareaRef}
              rows={1}
              placeholder="Message the agent…"
              aria-label="Message the agent"
              value={value}
              disabled={hardReason !== ''}
              onChange={(e) => {
                setValue(e.target.value)
                grow(e.currentTarget)
              }}
              onKeyDown={onKeyDown}
            />
            <div className="ctoolbar">
              <div className="ct-right">
                <button
                  type="button"
                  className="csend"
                  aria-label="Send message"
                  title={sendReason || undefined}
                  disabled={sendDisabled}
                  onClick={() => void submit()}
                >
                  <Icon name="up" />
                </button>
              </div>
            </div>
          </div>
        </div>
        <div className="chint">
          <span>
            <kbd>Enter</kbd> send · <kbd>Shift+Enter</kbd> newline
          </span>
          {hintReason && <span className="muted">{hintReason}</span>}
        </div>
      </div>
    </div>
  )
}
