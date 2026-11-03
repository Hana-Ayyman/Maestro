/**
 * Connection to bridge/ui_bridge.py, which joins the team's TCP server as module "ui"
 * and relays messages both ways unchanged. Reconnects every 2 s like the Python modules.
 * Disable with ?bridge=off (gallery screenshots, offline demos).
 */
import { TIMING } from '../config/context'
import { useConnection } from '../store/connection'
import { inputBus } from './inputBus'
import type { MaestroMessage } from './messages'

export const BRIDGE_URL: string = import.meta.env.VITE_BRIDGE_URL ?? 'ws://127.0.0.1:8765'

let socket: WebSocket | null = null

export function startWsAdapter(): () => void {
  const set = useConnection.getState().set
  if (new URLSearchParams(window.location.search).get('bridge') === 'off') {
    set({ bridge: 'off' })
    return () => {}
  }
  let stopped = false
  let retry: ReturnType<typeof setTimeout> | undefined

  const connect = () => {
    set({ bridge: 'connecting' })
    const ws = new WebSocket(BRIDGE_URL)
    socket = ws
    ws.onopen = () => set({ bridge: 'open' })
    ws.onmessage = event => {
      let msg: { type?: unknown; data?: { server?: unknown } }
      try {
        msg = JSON.parse(String(event.data))
      } catch {
        return
      }
      if (msg.type === 'bridge_status') set({ server: !!msg.data?.server })
      else if (typeof msg.type === 'string') inputBus.publish(msg as MaestroMessage, 'ws')
    }
    ws.onclose = () => {
      if (socket === ws) socket = null
      // A stopped adapter (React dev double-mount, page leave) must not overwrite the live one's state.
      if (stopped) return
      set({ bridge: 'closed', server: false })
      retry = setTimeout(connect, TIMING.reconnectMs)
    }
  }

  connect()
  return () => {
    stopped = true
    clearTimeout(retry)
    socket?.close()
  }
}

/** Sends to the team server through the bridge. Returns false when not connected. */
export function sendToServer(message: MaestroMessage): boolean {
  if (socket?.readyState !== WebSocket.OPEN) return false
  socket.send(JSON.stringify(message))
  return true
}
