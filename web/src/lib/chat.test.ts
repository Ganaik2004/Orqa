import { describe, expect, it } from 'vitest'
import { NEAR_BOTTOM_PX, eventText, isNearBottom, isRenderableEvent } from './chat'
import type { ChatEvent } from './types'

function ev(overrides: Partial<ChatEvent> = {}): ChatEvent {
  return {
    id: 'e1',
    sessionId: 's1',
    seq: 1,
    rev: 1,
    type: 'agent_message',
    content: { text: 'hi' },
    createdAt: '2026-01-01T00:00:00.000Z',
    ...overrides,
  }
}

describe('eventText', () => {
  it('returns the string text or an empty string', () => {
    expect(eventText(ev({ content: { text: 'hello' } }))).toBe('hello')
    expect(eventText(ev({ content: { text: 42 } }))).toBe('')
    expect(eventText(ev({ content: {} }))).toBe('')
  })
})

describe('isRenderableEvent', () => {
  it('renders user messages and agent messages', () => {
    expect(isRenderableEvent(ev({ type: 'user_message' }))).toBe(true)
    expect(isRenderableEvent(ev({ type: 'agent_message', content: { text: 'hi' } }))).toBe(true)
  })

  it('renders a streaming agent message even before its first chunk', () => {
    expect(isRenderableEvent(ev({ type: 'agent_message', content: { text: '', streaming: true } }))).toBe(true)
    expect(isRenderableEvent(ev({ type: 'agent_message', content: { text: '', streaming: false } }))).toBe(false)
  })

  it('renders system lines only when they carry text', () => {
    expect(isRenderableEvent(ev({ type: 'system', content: { text: 'Session started' } }))).toBe(true)
    expect(isRenderableEvent(ev({ type: 'system', content: { modeId: 'default' } }))).toBe(false)
  })

  it('hides P16 and P14 event types', () => {
    for (const type of ['tool_call', 'thinking', 'plan', 'permission', 'error'] as const) {
      expect(isRenderableEvent(ev({ type }))).toBe(false)
    }
  })
})

describe('isNearBottom', () => {
  const metrics = (scrollHeight: number, scrollTop: number, clientHeight: number) => ({
    scrollHeight,
    scrollTop,
    clientHeight,
  })

  it('is true within the default 90px window from the bottom', () => {
    expect(NEAR_BOTTOM_PX).toBe(90)
    expect(isNearBottom(metrics(1000, 411, 500))).toBe(true) // 89px away
    expect(isNearBottom(metrics(1000, 500, 500))).toBe(true) // at the bottom
  })

  it('is false once the gap reaches the threshold', () => {
    expect(isNearBottom(metrics(1000, 410, 500))).toBe(false) // 90px away
    expect(isNearBottom(metrics(1000, 0, 500))).toBe(false)
  })

  it('honours a custom threshold', () => {
    expect(isNearBottom(metrics(1000, 400, 500), 50)).toBe(false)
    expect(isNearBottom(metrics(1000, 460, 500), 50)).toBe(true)
  })
})
