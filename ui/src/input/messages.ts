/**
 * Maestro socket messages, typed by hand from Mazen's message-format.json
 * (agreement #2), plus the additive requests in docs/context-rules.md §6
 * (marked "requested"). Field names match the JSON exactly.
 */
import type { GestureName, Mode } from '../config/gestures'

export type Source = 'gesture' | 'bluetooth' | 'server' | 'context' | 'ui'
export type Screen = 'users' | 'home' | 'now_playing' | 'search' | 'library' | 'playlist' | 'add_to_playlist' | 'help'

export type Action =
  | 'play_pause' | 'next_track' | 'previous_track' | 'volume_up' | 'volume_down' | 'like' | 'unlike' | 'back' | 'none'
  // requested (context-rules §6.1)
  | 'focus_up' | 'focus_down' | 'focus_left' | 'focus_right' | 'select' | 'pause' | 'resume'

interface Msg<T extends string, D> {
  type: T
  source: Source
  /** Unix time in seconds. */
  ts: number
  data: D
}

export type HelloMsg = Msg<'hello', { module: 'gesture' | 'bluetooth' | 'context' | 'ui'; version?: number }>
export type GestureDetectedMsg = Msg<'gesture_detected', {
  gesture: GestureName
  mode: Mode
  score?: number
  hand?: 'right' | 'left'
  duration_ms?: number
}>
export type ModeChangedMsg = Msg<'mode_changed', { mode: Mode }>
export type SetModeMsg = Msg<'set_mode', { mode: Mode }>
export type PresenceChangedMsg = Msg<'presence_changed', { present: boolean }>
export type UserDiscoveredMsg = Msg<'user_discovered', {
  user_id: string
  device_address: string
  name?: string
  device_name?: string
  rssi?: number
}>
export type UserLostMsg = Msg<'user_lost', { user_id: string; device_address?: string }>

/** content keys from context-rules §4. Receivers ignore keys they don't know. */
export interface LoadContentContent {
  greeting?: string
  suggested?: string
  newcomer?: string | null
  overlay?: 'away' | null
  playlist?: string
  first_visit?: boolean
  message?: string
  [key: string]: unknown
}

export type LoadContentMsg = Msg<'load_content', {
  screen: Screen
  user_id?: string | null
  action?: Action
  content?: LoadContentContent
  trigger?: { kind?: 'gesture' | 'user' | 'presence' | 'manual'; value?: string }
}>

/** requested (context-rules §6.2): the UI reports its screen after every change. */
export type UiStateMsg = Msg<'ui_state', { screen: Screen | null; user_id: string | null; playing: boolean; undo_open: boolean }>

export type MaestroMessage =
  | HelloMsg | GestureDetectedMsg | ModeChangedMsg | SetModeMsg | PresenceChangedMsg
  | UserDiscoveredMsg | UserLostMsg | LoadContentMsg | UiStateMsg

export type MessageType = MaestroMessage['type']
export type MessageOf<T extends MessageType> = Extract<MaestroMessage, { type: T }>

/**
 * Sent by bridge/ui_bridge.py to the browser only; never on the team socket.
 * Tells the UI whether the bridge currently reaches the team server.
 */
export interface BridgeStatus {
  type: 'bridge_status'
  data: { server: boolean; host: string; port: number }
}

export const makeMessage = <T extends MessageType>(type: T, source: Source, data: MessageOf<T>['data']): MessageOf<T> =>
  ({ type, source, ts: Date.now() / 1000, data }) as MessageOf<T>
