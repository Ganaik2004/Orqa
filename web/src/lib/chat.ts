// P13 renders plain-text chat only: user and agent messages plus system lines.
// Tool calls, thinking, plans, permissions and errors are P14/P16.
import type { ChatEvent } from './types'

const RENDERABLE_TYPES = new Set(['user_message', 'agent_message', 'system'])

export function eventText(event: ChatEvent): string {
  return typeof event.content.text === 'string' ? event.content.text : ''
}

export function isRenderableEvent(event: ChatEvent): boolean {
  if (!RENDERABLE_TYPES.has(event.type)) return false
  if (event.type === 'system') return eventText(event).length > 0
  if (event.type === 'agent_message') return eventText(event).length > 0 || event.content.streaming === true
  return true
}

export const NEAR_BOTTOM_PX = 90

/** "Near the bottom" is the reference's 90px window from the end of the scroll. */
export function isNearBottom(
  el: { scrollHeight: number; scrollTop: number; clientHeight: number },
  threshold = NEAR_BOTTOM_PX,
): boolean {
  return el.scrollHeight - el.scrollTop - el.clientHeight < threshold
}
