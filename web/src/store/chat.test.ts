import { beforeEach, describe, expect, it } from 'vitest'
import {
  addLocalMessage,
  applyEvent,
  applyEvents,
  createSessionChatState,
  reconcileUserMessage,
  restartLocalMessage,
  settleLocalMessage,
  sortedEvents,
  useChatStore,
} from './chat'
import type { SessionChatState } from './chat'
import type { ChatEvent } from '../lib/types'

function event(overrides: Partial<ChatEvent> = {}): ChatEvent {
  return {
    id: 'ev-1',
    sessionId: 's1',
    seq: 1,
    rev: 1,
    type: 'agent_message',
    content: { text: 'hi' },
    createdAt: '2026-01-01T00:00:00.000Z',
    ...overrides,
  }
}

function stateWith(events: ChatEvent[]): SessionChatState {
  return applyEvents(createSessionChatState(), events)
}

describe('applyEvent', () => {
  it('inserts a new seq', () => {
    const state = applyEvent(createSessionChatState(), event())
    expect(state.events[1].content.text).toBe('hi')
  })

  it('replaces the same seq when rev is higher', () => {
    const first = applyEvent(createSessionChatState(), event({ rev: 1, content: { text: 'Hel' } }))
    const second = applyEvent(first, event({ rev: 2, content: { text: 'Hello' } }))
    expect(second.events[1].content.text).toBe('Hello')
    expect(second.events[1].rev).toBe(2)
  })

  it('ignores an equal or older rev for the same seq', () => {
    const fresh = applyEvent(createSessionChatState(), event({ rev: 3, content: { text: 'final' } }))
    expect(applyEvent(fresh, event({ rev: 3, content: { text: 'same' } }))).toBe(fresh)
    expect(applyEvent(fresh, event({ rev: 2, content: { text: 'stale' } }))).toBe(fresh)
  })
})

describe('applyEvents + sortedEvents', () => {
  it('merges history and live events by seq without duplicates', () => {
    const history = [
      event({ seq: 2, content: { text: 'two' } }),
      event({ seq: 1, content: { text: 'one' } }),
    ]
    const merged = applyEvents(stateWith(history), [
      event({ seq: 2, rev: 2, content: { text: 'two!' } }),
      event({ seq: 3, content: { text: 'three' } }),
    ])
    expect(sortedEvents(merged).map((e) => e.seq)).toEqual([1, 2, 3])
    expect(sortedEvents(merged)[1].content.text).toBe('two!')
    expect(Object.keys(merged.events)).toHaveLength(3)
  })
})

describe('local user messages', () => {
  it('adds a sending bubble and locks sending', () => {
    const { state, localId } = addLocalMessage(createSessionChatState(), 'fix the bug')
    expect(state.sending).toBe(true)
    expect(state.local).toHaveLength(1)
    expect(state.local[0]).toMatchObject({ localId, text: 'fix the bug', state: 'sending' })
  })

  it('settles to sent or failed and releases the send lock', () => {
    const added = addLocalMessage(createSessionChatState(), 'hi')
    const sent = settleLocalMessage(added.state, added.localId, 'sent')
    expect(sent.sending).toBe(false)
    expect(sent.local[0].state).toBe('sent')
    const failed = settleLocalMessage(added.state, added.localId, 'failed')
    expect(failed.local[0].state).toBe('failed')
  })

  it('settling a bubble that was already reconciled still clears sending', () => {
    const added = addLocalMessage(createSessionChatState(), 'hi')
    const after = settleLocalMessage(added.state, 'local-gone', 'sent')
    expect(after.sending).toBe(false)
    expect(after.local).toHaveLength(1)
  })

  it('stores the error on a failed bubble and clears it on success', () => {
    const added = addLocalMessage(createSessionChatState(), 'hi')
    const failed = settleLocalMessage(added.state, added.localId, 'failed', 'daemon: failed to deliver')
    expect(failed.local[0].error).toBe('daemon: failed to deliver')
    const sent = settleLocalMessage(failed, added.localId, 'sent')
    expect(sent.local[0].error).toBeUndefined()
  })

  it('restarts a failed bubble for retry', () => {
    const added = addLocalMessage(createSessionChatState(), 'hi')
    const failed = settleLocalMessage(added.state, added.localId, 'failed', 'boom')
    const restarted = restartLocalMessage(failed, added.localId)
    expect(restarted.sending).toBe(true)
    expect(restarted.local[0]).toMatchObject({ state: 'sending' })
    expect(restarted.local[0].error).toBeUndefined()
  })

  it('reconciles the oldest matching optimistic bubble', () => {
    const first = addLocalMessage(createSessionChatState(), 'again')
    const settledFirst = settleLocalMessage(first.state, first.localId, 'sent')
    const second = addLocalMessage(settledFirst, 'again')
    const reconciled = reconcileUserMessage(second.state, 'again')
    expect(reconciled.local.map((m) => m.localId)).toEqual([second.localId])
  })

  it('does not reconcile a failed bubble or a different text', () => {
    const added = addLocalMessage(createSessionChatState(), 'hello')
    const failed = settleLocalMessage(added.state, added.localId, 'failed')
    expect(reconcileUserMessage(failed, 'hello')).toBe(failed)
    const sending = addLocalMessage(createSessionChatState(), 'hello').state
    expect(reconcileUserMessage(sending, 'other')).toBe(sending)
  })
})

describe('useChatStore', () => {
  beforeEach(() => {
    useChatStore.setState({ bySession: {} })
  })

  it('applies server events per session and reconciles a matching user bubble', () => {
    const store = useChatStore.getState()
    expect(store.startLocalMessage('s1', 'fix the bug')).not.toBeNull()
    store.applyServerEvent('s1', event({ type: 'user_message', content: { text: 'fix the bug' } }))
    const s1 = useChatStore.getState().bySession.s1
    expect(s1.local).toHaveLength(0)
    expect(s1.events[1].type).toBe('user_message')
    expect(useChatStore.getState().bySession.s2).toBeUndefined()
  })

  it('blocks a second send while the first is in flight', () => {
    const store = useChatStore.getState()
    expect(store.startLocalMessage('s1', 'one')).not.toBeNull()
    expect(store.startLocalMessage('s1', 'two')).toBeNull()
  })

  it('tracks history loading, success and failure', () => {
    const store = useChatStore.getState()
    store.beginHistory('s1')
    expect(useChatStore.getState().bySession.s1.loading).toBe(true)

    store.receiveHistory('s1', [event({ seq: 1 }), event({ seq: 2 })])
    const loaded = useChatStore.getState().bySession.s1
    expect(loaded.loaded).toBe(true)
    expect(loaded.loading).toBe(false)
    expect(loaded.error).toBeNull()
    expect(sortedEvents(loaded).map((e) => e.seq)).toEqual([1, 2])

    store.failHistory('s1', 'boom')
    expect(useChatStore.getState().bySession.s1.error).toBe('boom')
  })

  it('finishLocalMessage marks the bubble failed per session', () => {
    const store = useChatStore.getState()
    const localId = store.startLocalMessage('s1', 'oops')
    expect(localId).not.toBeNull()
    store.finishLocalMessage('s1', localId as string, 'failed', 'boom')
    const s1 = useChatStore.getState().bySession.s1
    expect(s1.local[0].state).toBe('failed')
    expect(s1.local[0].error).toBe('boom')
    expect(s1.sending).toBe(false)
  })

  it('retryLocalMessage restarts a failed bubble only', () => {
    const store = useChatStore.getState()
    const localId = store.startLocalMessage('s1', 'oops') as string
    store.finishLocalMessage('s1', localId, 'failed', 'boom')
    expect(store.retryLocalMessage('s1', localId)).toBe(true)
    expect(useChatStore.getState().bySession.s1.local[0].state).toBe('sending')
    expect(useChatStore.getState().bySession.s1.sending).toBe(true)

    store.finishLocalMessage('s1', localId, 'sent')
    expect(store.retryLocalMessage('s1', localId)).toBe(false)
  })

  it('receiveHistory reconciles a matching optimistic bubble and ignores stale revs', () => {
    const store = useChatStore.getState()
    store.startLocalMessage('s1', 'hi')
    store.receiveHistory('s1', [
      event({ seq: 1, type: 'user_message', content: { text: 'hi' } }),
      event({ seq: 2, rev: 1, content: { text: 'one' } }),
    ])
    const s1 = useChatStore.getState().bySession.s1
    expect(s1.local).toHaveLength(0)
    expect(s1.loaded).toBe(true)
    expect(s1.events[1].type).toBe('user_message')

    store.receiveHistory('s1', [event({ seq: 2, rev: 1, content: { text: 'stale' } })])
    expect(useChatStore.getState().bySession.s1.events[2].content.text).toBe('one')
  })

  it('keeps the send lock per session', () => {
    const store = useChatStore.getState()
    expect(store.startLocalMessage('s1', 'one')).not.toBeNull()
    expect(store.startLocalMessage('s2', 'two')).not.toBeNull()
    expect(store.startLocalMessage('s1', 'again')).toBeNull()
  })
})
