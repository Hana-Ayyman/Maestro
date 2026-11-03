/**
 * The gesture map. Names are fixed by agreement #1 (Mazen's gestures.md);
 * what they do on each screen follows docs/context-rules.md §2.5. This is the only
 * place gesture names, labels and per-screen meaning live.
 */
import type { Action, Screen } from '../input/messages'

export const HAND_GESTURES = ['open_palm', 'fist', 'thumb_up', 'thumb_down', 'thumb_left', 'thumb_right', 'point_up', 'point_down'] as const
export const MAESTRO_GESTURES = ['swipe_left', 'swipe_right', 'swipe_up', 'swipe_down', 'circle', 'check', 'z'] as const
export type GestureName = (typeof HAND_GESTURES)[number] | (typeof MAESTRO_GESTURES)[number]
export type Mode = 'hand' | 'maestro'

export interface GestureInfo {
  emoji: string
  label: string
  /** How to perform it, for the help screen (wording from gestures.md). */
  how: string
  mode: Mode
}

export const GESTURES: Record<GestureName, GestureInfo> = {
  open_palm: { emoji: '✋', label: 'Open palm', how: 'Open hand, palm to the camera', mode: 'hand' },
  fist: { emoji: '✊', label: 'Fist', how: 'Closed fist', mode: 'hand' },
  thumb_up: { emoji: '👍', label: 'Thumbs up', how: 'Thumb up', mode: 'hand' },
  thumb_down: { emoji: '👎', label: 'Thumbs down', how: 'Thumb down', mode: 'hand' },
  thumb_right: { emoji: '👉', label: 'Thumb right', how: 'Thumb pointing to your right', mode: 'hand' },
  thumb_left: { emoji: '👈', label: 'Thumb left', how: 'Thumb pointing to your left', mode: 'hand' },
  point_up: { emoji: '☝️', label: 'Point up', how: 'Index finger up, other fingers curled', mode: 'hand' },
  point_down: { emoji: '👇', label: 'Point down', how: 'Index finger down, other fingers curled', mode: 'hand' },
  swipe_right: { emoji: '➡️', label: 'Swipe right', how: 'Move your hand right in a straight line', mode: 'maestro' },
  swipe_left: { emoji: '⬅️', label: 'Swipe left', how: 'Move your hand left', mode: 'maestro' },
  swipe_up: { emoji: '⬆️', label: 'Swipe up', how: 'Move your hand straight up', mode: 'maestro' },
  swipe_down: { emoji: '⬇️', label: 'Swipe down', how: 'Move your hand down, staying above the line', mode: 'maestro' },
  circle: { emoji: '⭕', label: 'Circle', how: 'Draw a circle, either direction', mode: 'maestro' },
  check: { emoji: '✔️', label: 'Check', how: 'Draw a tick: short stroke down, long stroke up', mode: 'maestro' },
  z: { emoji: 'Ⓩ', label: 'Z', how: 'Draw a Z', mode: 'maestro' },
}

/** 🤟 held 1.5 s switches mode inside the gesture module (sent as mode_changed, never gesture_detected). */
export const MODE_SWITCH = { emoji: '🤟', label: 'Hold 1.5s', how: 'Love-you sign (index and pinky up), held 1.5 s' }

export const MODES: Record<Mode, { emoji: string; label: string; toast: string }> = {
  hand: { emoji: '✋', label: 'Hand mode', toast: 'Hand mode: hold a pose still' },
  maestro: { emoji: '🎼', label: 'Maestro mode', toast: 'Maestro mode: draw with your finger' },
}

/** What a gesture means, independent of mode: the hand / Maestro pairs of context-rules §2.5. */
export type Intent = 'play_pause' | 'right' | 'left' | 'up' | 'down' | 'yes' | 'unlike' | 'back'

export const INTENT: Record<GestureName, Intent> = {
  open_palm: 'play_pause', circle: 'play_pause',
  thumb_right: 'right', swipe_right: 'right',
  thumb_left: 'left', swipe_left: 'left',
  point_up: 'up', swipe_up: 'up',
  point_down: 'down', swipe_down: 'down',
  thumb_up: 'yes', check: 'yes',
  thumb_down: 'unlike',
  fist: 'back', z: 'back',
}

/** Now Playing uses the player meaning; every other screen moves the highlight (context-rules §2.5). */
export const ACTIONS: Record<'now_playing' | 'browse', Record<Intent, Action>> = {
  now_playing: {
    play_pause: 'play_pause', right: 'next_track', left: 'previous_track', up: 'volume_up', down: 'volume_down',
    yes: 'like', unlike: 'unlike', back: 'back',
  },
  browse: {
    play_pause: 'play_pause', right: 'focus_right', left: 'focus_left', up: 'focus_up', down: 'focus_down',
    yes: 'select', unlike: 'unlike', back: 'back',
  },
}

/** What each intent does, in words, for the help screen: Now Playing meaning · elsewhere. */
export const INTENT_LABELS: Record<Intent, string> = {
  play_pause: 'Play / pause',
  right: 'Next track · move right',
  left: 'Previous track · move left',
  up: 'Volume up · move up',
  down: 'Volume down · move down',
  yes: 'Favorite · select · confirm',
  unlike: 'Remove from Favorites',
  back: 'Back · cancel · undo',
}

export const actionFor =(screen: Screen | null, intent: Intent): Action =>
  ACTIONS[screen === 'now_playing' ? 'now_playing' : 'browse'][intent]

export const gesturesFor = (intent: Intent, mode: Mode): GestureName[] =>
  (Object.keys(INTENT) as GestureName[]).filter(g => INTENT[g] === intent && GESTURES[g].mode === mode)

/** One chip in the gesture hint strip (Phase 1 §1.9): the gestures for these intents, in the current mode. */
export interface Hint {
  intents: Intent[]
  label: string
}

const MOVE: Hint = { intents: ['up', 'down', 'left', 'right'], label: 'Move highlight' }

export const HINTS: Record<Screen, Hint[]> = {
  users: [{ intents: ['left', 'right'], label: 'Move' }, { intents: ['yes'], label: 'Select profile' }],
  home: [MOVE, { intents: ['yes'], label: 'Open · play' }, { intents: ['play_pause'], label: 'Play/Pause' }, { intents: ['back'], label: 'Back' }],
  now_playing: [
    { intents: ['play_pause'], label: 'Play/Pause' },
    { intents: ['left', 'right'], label: 'Prev / Next' },
    { intents: ['up', 'down'], label: 'Volume' },
    { intents: ['yes'], label: 'Favorite' },
    { intents: ['unlike'], label: 'Unfavorite' },
    { intents: ['back'], label: 'Back' },
  ],
  search: [MOVE, { intents: ['yes'], label: 'Type key · play result' }, { intents: ['back'], label: 'Back' }],
  library: [MOVE, { intents: ['yes'], label: 'Open' }, { intents: ['play_pause'], label: 'Play/Pause' }, { intents: ['back'], label: 'Back' }],
  playlist: [
    { intents: ['up', 'down'], label: 'Highlight row' },
    { intents: ['left', 'right'], label: '♥ / ＋ on the row' },
    { intents: ['yes'], label: 'Play row · select' },
    { intents: ['unlike'], label: 'Unfavorite row' },
    { intents: ['back'], label: 'Back' },
  ],
  add_to_playlist: [{ intents: ['up', 'down'], label: 'Move' }, { intents: ['yes'], label: 'Choose' }, { intents: ['back'], label: 'Cancel' }],
  help: [{ intents: ['back'], label: 'Close help' }],
}
