// The chat half of the workspace: history + live events, plain-text bubbles
// (user, agent, system) and the composer. Rich-chat renderers are P16.
import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { api } from '../api/client'
import { useChatHistory } from '../hooks/useChatHistory'
import { sortedEvents, useChatStore } from '../store/chat'
import { eventText, isNearBottom, isRenderableEvent } from '../lib/chat'
import type { AgentSession, ChatEvent, LocalUserMessage } from '../lib/types'
import { EmptyState, ErrorBanner, TimeEl } from './ui'
import { Gem, Icon, Spinner } from '../lib/icons'
import { ChatComposer } from './ChatComposer'

const EMPTY_LOCAL: LocalUserMessage[] = []

function UserEventBubble({ event }: { event: ChatEvent }) {
  const text = eventText(event)
  return (
    <div className="ev">
      <div className="ev-user">
        {text && <div className="bubble">{text}</div>}
        <div className="meta">
          <TimeEl ts={event.createdAt} />
        </div>
      </div>
    </div>
  )
}

function AgentEventBubble({ event }: { event: ChatEvent }) {
  const text = eventText(event)
  const streaming = event.content.streaming === true
  return (
    <div className="ev">
      <div className="ev-agent">
        <div className="who">
          <Icon name="sparkles" /> Command Code
          {streaming && (
            <span className="muted cap" style={{ textTransform: 'none', fontWeight: 500 }}>
              streaming…
            </span>
          )}
        </div>
        <div className="body">
          <span>{text}</span>
          {streaming && <span className="caret" />}
        </div>
        <div className="ev-time">
          <TimeEl ts={event.createdAt} />
        </div>
      </div>
    </div>
  )
}

function SystemEventLine({ event }: { event: ChatEvent }) {
  return (
    <div className="ev">
      <div className="ev-system">
        {eventText(event)} · <TimeEl ts={event.createdAt} />
      </div>
    </div>
  )
}

function ChatEventBubble({ event }: { event: ChatEvent }) {
  if (event.type === 'user_message') return <UserEventBubble event={event} />
  if (event.type === 'agent_message') return <AgentEventBubble event={event} />
  return <SystemEventLine event={event} />
}

function LocalUserBubble({
  message,
  onRetry,
}: {
  message: LocalUserMessage
  onRetry: (localId: string) => void
}) {
  return (
    <div className="ev">
      <div className="ev-user">
        <div className="bubble">{message.text}</div>
        <div className="meta">
          {message.state === 'sending' && (
            <span className="dchip queued">
              <Spinner /> Sending…
            </span>
          )}
          {message.state === 'failed' && (
            <>
              <span className="dchip failed" title={message.error}>
                <Icon name="xCircle" /> Failed to send
              </span>
              <button type="button" className="btn btn-sec btn-xs" onClick={() => onRetry(message.localId)}>
                <Icon name="refresh" /> <span>Retry</span>
              </button>
            </>
          )}
          {message.state === 'sent' && <TimeEl ts={message.createdAt} />}
        </div>
      </div>
    </div>
  )
}

export function ChatPane({ session }: { session?: AgentSession }) {
  const sessionId = session?.id ?? null
  const { retry } = useChatHistory(sessionId)
  const chat = useChatStore((s) => (sessionId ? s.bySession[sessionId] : undefined))

  const scrollRef = useRef<HTMLDivElement | null>(null)
  const [nearBottom, setNearBottom] = useState(true)
  const [seenSeq, setSeenSeq] = useState(0)
  const firstLoadRef = useRef(true)
  const prevNearRef = useRef(true)
  const rafRef = useRef<number | null>(null)

  useEffect(() => {
    return () => {
      if (rafRef.current !== null) cancelAnimationFrame(rafRef.current)
    }
  }, [])

  const retryLocal = useCallback(
    async (localId: string) => {
      if (!sessionId) return
      const state = useChatStore.getState().bySession[sessionId]
      const message = state?.local.find((m) => m.localId === localId)
      if (!message) return
      if (!useChatStore.getState().retryLocalMessage(sessionId, localId)) return
      setNearBottom(true)
      try {
        await api.sendMessage(sessionId, message.text)
        useChatStore.getState().finishLocalMessage(sessionId, localId, 'sent')
      } catch (e) {
        useChatStore.getState().finishLocalMessage(sessionId, localId, 'failed', (e as Error).message)
      }
    },
    [sessionId],
  )

  const send = useCallback(
    async (text: string) => {
      if (!sessionId) return
      const localId = useChatStore.getState().startLocalMessage(sessionId, text)
      if (localId === null) return
      setNearBottom(true)
      try {
        await api.sendMessage(sessionId, text)
        useChatStore.getState().finishLocalMessage(sessionId, localId, 'sent')
      } catch (e) {
        useChatStore.getState().finishLocalMessage(sessionId, localId, 'failed', (e as Error).message)
      }
    },
    [sessionId],
  )

  const events = useMemo(() => (chat ? sortedEvents(chat) : []), [chat])
  const renderable = useMemo(() => events.filter(isRenderableEvent), [events])
  const local = chat?.local ?? EMPTY_LOCAL
  const hasContent = renderable.length > 0 || local.length > 0
  const unseen = nearBottom ? 0 : renderable.filter((event) => event.type !== 'system' && event.seq > seenSeq).length

  const latestRenderableSeq = () => {
    const state = sessionId ? useChatStore.getState().bySession[sessionId] : undefined
    const now = state ? sortedEvents(state).filter(isRenderableEvent) : []
    return now.length > 0 ? now[now.length - 1].seq : 0
  }

  useEffect(() => {
    const el = scrollRef.current
    if (!el || !session || !chat?.loaded) return
    if (firstLoadRef.current) {
      firstLoadRef.current = false
      el.scrollTop = el.scrollHeight
      return
    }
    if (nearBottom) el.scrollTop = el.scrollHeight
  }, [renderable, local, chat?.loaded, session, nearBottom])

  const handleScroll = () => {
    if (rafRef.current !== null) return
    rafRef.current = requestAnimationFrame(() => {
      rafRef.current = null
      const el = scrollRef.current
      if (!el) return
      const near = isNearBottom(el)
      if (near !== prevNearRef.current) {
        prevNearRef.current = near
        setSeenSeq(latestRenderableSeq())
      }
      setNearBottom((prev) => (prev === near ? prev : near))
    })
  }

  const jumpToLatest = () => {
    const el = scrollRef.current
    if (!el) return
    const reduced = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches ?? false
    if (typeof el.scrollTo === 'function') {
      el.scrollTo({ top: el.scrollHeight, behavior: reduced ? 'auto' : 'smooth' })
    } else {
      el.scrollTop = el.scrollHeight
    }
    prevNearRef.current = true
    setNearBottom(true)
    setSeenSeq(latestRenderableSeq())
  }

  let body
  if (!session) {
    body = (
      <EmptyState
        icon="sparkles"
        title="No agent session yet"
        hint="Create a worktree with a task prompt to start one."
      />
    )
  } else if (chat?.error) {
    body = <ErrorBanner message={chat.error} onRetry={retry} />
  } else if (!chat?.loaded) {
    body = (
      <>
        <div className="skel skel-line" style={{ width: '60%' }} />
        <div className="skel skel-line" style={{ width: '85%' }} />
        <div className="skel skel-line" style={{ width: '70%' }} />
      </>
    )
  } else if (!hasContent) {
    body = (
      <div className="chat-empty">
        <div className="ce-inner">
          <div className="ce-logo">
            <Gem size={46} id="chat-empty" />
          </div>
          <div className="ce-word">ORQA</div>
          <h2 className="ce-q">What should we work on?</h2>
        </div>
      </div>
    )
  } else {
    body = (
      <>
        {renderable.map((event) => (
          <ChatEventBubble key={event.seq} event={event} />
        ))}
        {local.map((message) => (
          <LocalUserBubble key={message.localId} message={message} onRetry={(id) => void retryLocal(id)} />
        ))}
      </>
    )
  }

  return (
    <section className="chat-pane" aria-label="Chat">
      <div className="chat-wrap">
        <div className="chat-scroll" ref={scrollRef} onScroll={handleScroll}>
          <div className="chat-list" role="log" aria-label="Conversation">
            {body}
          </div>
        </div>
        {unseen > 0 && (
          <button type="button" className="jumpbtn" onClick={jumpToLatest}>
            <Icon name="down" />
            <span>
              {unseen} new message{unseen === 1 ? '' : 's'}
            </span>
          </button>
        )}
      </div>
      {session?.status === 'working' && (
        <div className="proc">
          <span className="dot" />
          <span>Agent is working…</span>
        </div>
      )}
      <ChatComposer sessionStatus={session?.status ?? null} sending={chat?.sending ?? false} onSend={send} />
    </section>
  )
}
