/**
 * Maestro socket messages, typed by hand from Mazen's message-format.json
 * (agreement #2), plus the additive requests in docs/context-rules.md §6
 * (marked "requested"). Field names match the JSON exactly.
 */
import type { GestureName, Mode } from '../config/gestures'
import type { AgeBand, Emotion, Gender, Theme } from '../config/themes'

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
  // Phase IV (context-rules §8.4)
  theme?: Theme
  emotion?: Emotion | null
  object?: string | null
  identity?: { user_id: string; face: boolean; phone: boolean }
  /** CRUD by context: the UI shows it and runs `undo` on ✊ within 3 s. */
  toast?: { text: string; emoji?: string; undo?: { op: 'add_song' | 'remove_song'; playlist_id: string; song_id: string } }
  /** Data changed on the backend: reload. */
  refresh?: boolean
  /** A deletion the context proposes; the UI asks 👍 / ✊ before doing it (R13-D). */
  confirm?: { op: 'remove_song'; playlist_id: string; song_id: string; text: string }
  [key: string]: unknown
}

export type LoadContentMsg = Msg<'load_content', {
  screen: Screen
  user_id?: string | null
  action?: Action
  content?: LoadContentContent
  trigger?: { kind?: 'gesture' | 'user' | 'presence' | 'manual' | 'face' | 'object' | 'emotion' | 'gaze' | 'time'; value?: string }
}>

/** requested (context-rules §6.2): the UI reports its screen after every change. */
export type UiStateMsg = Msg<'ui_state', {
  screen: Screen | null; user_id: string | null; playing: boolean; undo_open: boolean
  /** Phase IV: the AR record shows this song; CRUD rules use its playlist. */
  track?: { id: string; title: string; artist: string; playlist_id: string | null; playing: boolean } | null
  /** An experiment runs under the shared profile: gaze keeps the participant's calibration. */
  experiment?: boolean
}>

// Phase IV camera messages (sent by the gesture module's process, docs/message-format.json)
export type ObjectDetectedMsg = Msg<'object_detected', { label: string; track_id: number; bbox?: number[]; conf?: number }>
export type ObjectLostMsg = Msg<'object_lost', { label: string; track_id: number }>
export type ObjectGestureMsg = Msg<'object_gesture', { label: string; track_id: number; gesture: GestureName; score?: number }>
export type FaceIdentifiedMsg = Msg<'face_identified', {
  user_id: string; score?: number; gender?: Gender | null; age_band?: AgeBand | null; estimated?: boolean
}>
export type FaceLostMsg = Msg<'face_lost', { user_id: string }>
export type EmotionChangedMsg = Msg<'emotion_changed', { emotion: Emotion; confidence?: number }>
/** Gaze in stage pixels (1440×900), about 15 per second. */
export type GazePointMsg = Msg<'gaze_point', { x: number; y: number; conf?: number }>
export type CalibrationMsg = Msg<'calibration', { phase: 'start' | 'point' | 'done' | 'result' | 'cancel'; x?: number; y?: number; error_px?: number; user_id?: string | null }>
/** Face enrollment between the Set up screen and the gesture process (vision/face/identify.py). */
export type EnrollmentMsg = Msg<'enrollment', {
  phase: 'status' | 'start' | 'cancel' | 'remove' | 'progress' | 'result'
  user_id?: string; taken?: number; count?: number; ok?: boolean; reason?: string; enrolled?: string[]
}>

export type MaestroMessage =
  | HelloMsg | GestureDetectedMsg | ModeChangedMsg | SetModeMsg | PresenceChangedMsg
  | UserDiscoveredMsg | UserLostMsg | LoadContentMsg | UiStateMsg
  | ObjectDetectedMsg | ObjectLostMsg | ObjectGestureMsg | FaceIdentifiedMsg | FaceLostMsg
  | EmotionChangedMsg | GazePointMsg | CalibrationMsg | EnrollmentMsg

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
