/**
 * Offline input source for development: produces the same messages the Python modules
 * send, so every screen can be tested without a camera, Bluetooth or server.
 * Used by the Dev Simulator. Messages go on the bus with origin 'local'.
 */
import { GESTURES, type GestureName, type Mode } from '../config/gestures'
import { USERS } from '../mocks/users'
import { useSession } from '../store/session'
import { inputBus } from './inputBus'
import { makeMessage, type LoadContentMsg } from './messages'

const publish = inputBus.publish.bind(inputBus)

export const mockInput = {
  gesture(gesture: GestureName) {
    const mode = GESTURES[gesture].mode
    publish(makeMessage('gesture_detected', 'gesture', mode === 'hand'
      ? { gesture, mode, duration_ms: 500 }
      : { gesture, mode, score: 0.62, hand: 'right', duration_ms: 900 }))
  },

  /** 🤟 held 1.5 s: the gesture module flips mode and announces it. */
  switchMode(mode?: Mode) {
    const next = mode ?? (useSession.getState().mode === 'hand' ? 'maestro' : 'hand')
    publish(makeMessage('mode_changed', 'gesture', { mode: next }))
  },

  presence(present: boolean) {
    publish(makeMessage('presence_changed', 'gesture', { present }))
  },

  userDiscovered(userId: string, rssi = -60) {
    const user = USERS.find(u => u.id === userId)
    publish(makeMessage('user_discovered', 'bluetooth', {
      user_id: userId, device_address: `AA:BB:CC:DD:EE:0${userId.slice(1)}`,
      name: user?.name, device_name: user?.bleName ?? undefined, rssi,
    }))
  },

  userLost(userId: string) {
    publish(makeMessage('user_lost', 'bluetooth', { user_id: userId, device_address: `AA:BB:CC:DD:EE:0${userId.slice(1)}` }))
  },

  loadContent(data: LoadContentMsg['data']) {
    publish(makeMessage('load_content', 'server', data))
  },
}
