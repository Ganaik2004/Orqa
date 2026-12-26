import { useEffect, useState } from 'react'
import { WsClient } from '../api/ws'
import { useServerStore } from '../store/store'
import { notifyAuthExpired } from './authEvents'

export type ConnectionStatus = 'connecting' | 'online' | 'offline'

// The TopBar only speaks when there is something to say: online is calm
// silence, the other two states get a small label.
export function statusLabel(status: ConnectionStatus): string | undefined {
  if (status === 'online') return undefined
  return status === 'connecting' ? '● connecting…' : '● offline — reconnecting…'
}

// One hook, one socket, three rules:
// 1. Every (re)connect first reloads the full truth, then events apply on
//    top — fetch first, follow events. Events that land mid-load converge:
//    the snapshot was read after the change was written, or the next event
//    carries it.
// 2. Any drop without the auth code shows the offline label; the WsClient
//    itself redials with backoff, so the hook only reflects, never retries.
// 3. Close code 4401 means the session died — raise the global expiry
//    signal; App's gate unmounts this hook and shows the login screen.
export function useRealtime(): ConnectionStatus {
  const [status, setStatus] = useState<ConnectionStatus>('connecting')
  const load = useServerStore((s) => s.load)
  const applyEvent = useServerStore((s) => s.applyEvent)

  useEffect(() => {
    const client = new WsClient('/ws', {
      onOpen: () => {
        setStatus('online')
        void load()
      },
      onMessage: (message) => {
        applyEvent(message)
      },
      onClose: (code) => {
        if (code === 4401) {
          notifyAuthExpired()
          return
        }
        setStatus('offline')
      },
    })
    client.start()
    return () => client.stop()
  }, [load, applyEvent])

  return status
}
