/**
 * Applies incoming messages to the app. The UI acts only on load_content
 * (context-rules §3); every other message is feedback or status:
 *   gesture_detected  → tracking card + hint chip glow + click, within 100 ms
 *   mode_changed      → mode badge, hint strip, toast
 *   presence_changed  → tracking card
 *   user_discovered / user_lost → phone chips
 *   load_content      → user, content, player action, highlight, screen
 * It also reports the current screen to the server (ui_state) after every route change.
 */
import { useEffect } from 'react'
import { useLocation, useNavigate, type NavigateFunction } from 'react-router-dom'
import { MODES } from '../config/gestures'
import { SCREENS, screenFromPath } from '../config/screens'
import { sound } from '../lib/sound'
import * as api from '../services/api'
import { useConnection } from '../store/connection'
import { useFocus, type Direction } from '../store/focus'
import { usePlayer } from '../store/player'
import { useSession } from '../store/session'
import { runBackHandler, useUi } from '../store/ui'
import { TIMING, timeOfDay } from '../config/context'
import { useTheme } from '../store/theme'
import { addGazePoint, useGaze } from '../store/gaze'
import { noteUndo, useExperiment } from '../store/experiment'
import { bumpDataVersion } from '../store/dataVersion'
import type { Song } from '../types'
import { inputBus, type Origin } from './inputBus'
import { makeMessage, type LoadContentMsg } from './messages'
import { sendToServer } from './wsAdapter'

const TRIGGER_EMOJI: Record<string, string> = { user: '📶', presence: '👋', gesture: '✋', manual: 'ℹ️', face: '🙂', object: '📦', emotion: '💬', gaze: '👀', time: '🕒' }

function sendUiState() {
  const s = useSession.getState()
  sendToServer(makeMessage('ui_state', 'ui', {
    screen: s.currentScreen, user_id: s.activeUserId,
    playing: usePlayer.getState().playing, undo_open: useUi.getState().undoOpen(),
    track: currentTrack(),
    experiment: !['off', 'done'].includes(useExperiment.getState().phase),
  }))
}

function currentTrack() {
  const p = usePlayer.getState()
  const song = p.current()
  return song ? { id: song.id, title: song.title, artist: song.artist, playlist_id: p.contextId, playing: p.playing } : null
}

/** Fist / Z: undo if an undo toast is showing, else close the top dialog, else go back one screen. */
function goBack(navigate: NavigateFunction) {
  if (useUi.getState().runUndo()) return noteUndo()
  if (runBackHandler()) return
  const screen = useSession.getState().currentScreen
  if (screen === 'users' || screen === 'home') return
  const idx = (window.history.state as { idx?: number } | null)?.idx ?? 0
  if (idx > 0) navigate(-1)
  else navigate(SCREENS.home.route)
}

async function navigateTo(navigate: NavigateFunction, data: LoadContentMsg['data']) {
  const { screen, content } = data
  const current = useSession.getState().currentScreen
  const userId = useSession.getState().activeUserId ?? 'guest'
  if (screen === 'playlist') {
    if (!content?.playlist) {
      if (current !== 'playlist') navigate(SCREENS.library.route)
      return
    }
    const playlist = await api.findPlaylistByName(userId, content.playlist)
    if (playlist) navigate(`${SCREENS.playlist.route}/${playlist.id}`)
    return
  }
  if (screen === current) return
  if (screen === 'add_to_playlist') {
    const song = usePlayer.getState().current()
    if (song) openOverlay(navigate, `${SCREENS.add_to_playlist.route}/${song.id}`)
    return
  }
  if (screen === 'help') return openOverlay(navigate, SCREENS.help.route)
  navigate(SCREENS[screen].route, { replace: screen === 'users' || screen === 'home' })
}

/** Add to playlist and Help are overlays (Figures 8, 9): the current screen stays visible, dimmed, behind them. */
export function openOverlay(navigate: NavigateFunction, path: string) {
  const { pathname, search, hash } = window.location
  const background = { pathname, search, hash, state: null, key: 'background' }
  navigate(path, { state: { background } })
}

/** Choosing a profile on "Who's listening?" (or Guest, R6). The UI reports it with ui_state, so the
 *  context module learns the user from the next ui_state. */
export function signInLocally(navigate: NavigateFunction, userId: string, name: string) {
  const tod = timeOfDay()
  useSession.getState().set({ activeUserId: userId, greeting: tod.greeting, suggested: tod.playlist, newcomer: null })
  void usePlayer.getState().loadFavorites()
  useUi.getState().showToast({ emoji: userId === 'guest' ? '👤' : '✅', text: `Signed in: ${name}`, small: userId === 'guest' ? 'Guest saves nothing' : undefined })
  navigate(SCREENS.home.route, { replace: true })
}

function applyAction(navigate: NavigateFunction, action: LoadContentMsg['data']['action']) {
  const player = usePlayer.getState()
  const focus = useFocus.getState()
  switch (action) {
    case 'play_pause': return player.togglePlay()
    case 'pause': return player.pause()
    case 'resume': return player.resume()
    case 'next_track': return player.next()
    case 'previous_track': return player.prev()
    case 'volume_up': return player.changeVolume(1)
    case 'volume_down': return player.changeVolume(-1)
    case 'like':
    case 'unlike': {
      // A dialog is open (e.g. the context's "Remove this song?"): 👍 / ✓ answers it.
      if (action === 'like' && focus.scopes[focus.scopes.length - 1] !== 'main') {
        if (focus.select()) sound.click()
        return
      }
      // On Now Playing: the playing song. Elsewhere: the highlighted song row, if any.
      const onRow = useSession.getState().currentScreen !== 'now_playing'
      const song = onRow ? (focus.focusedMeta()?.song as Song | undefined) : undefined
      return void player.setLiked(action === 'like', song ?? player.current())
    }
    case 'focus_up':
    case 'focus_down':
    case 'focus_left':
    case 'focus_right':
      if (focus.move(action.slice(6) as Direction)) sound.click()
      return
    case 'select':
      if (focus.select()) sound.click()
      return
    case 'back': return goBack(navigate)
    default: return
  }
}

async function applyLoadContent(navigate: NavigateFunction, data: LoadContentMsg['data']) {
  const session = useSession.getState()
  const content = data.content ?? {}

  if (data.user_id !== undefined && data.user_id !== session.activeUserId) {
    session.set({ activeUserId: data.user_id })
    void usePlayer.getState().loadFavorites()
  }
  // Phase IV: the context theme, the camera context and context-driven CRUD (context-rules §8).
  // During the experiment the theme is held constant (protocol §8: one less thing that varies).
  if (content.theme && ['off', 'done'].includes(useExperiment.getState().phase)) useTheme.getState().setTheme(content.theme)
  const patch: Parameters<typeof session.set>[0] = {}
  if (content.emotion !== undefined) patch.emotion = content.emotion ?? null
  if (content.identity) patch.identity = { face: content.identity.face, phone: content.identity.phone }
  if (content.refresh) bumpDataVersion()
  if (content.confirm) {
    useUi.setState({ contextConfirm: { ...content.confirm, userId: data.user_id ?? session.activeUserId ?? 'guest' } })
  }
  if (content.toast) {
    const { undo, text, emoji } = content.toast
    const userId = data.user_id ?? session.activeUserId ?? 'guest'
    useUi.getState().showToast({
      emoji: emoji ?? TRIGGER_EMOJI[data.trigger?.kind ?? 'manual'] ?? 'ℹ️', text,
      small: undo ? '✊ Undo · 3s' : undefined,
      undo: undo ? () => void (undo.op === 'add_song'
        ? api.addSongToPlaylist(userId, undo.playlist_id, undo.song_id)
        : api.removeSongFromPlaylist(userId, undo.playlist_id, undo.song_id)).then(bumpDataVersion) : undefined,
    })
  }
  if (content.greeting !== undefined) patch.greeting = content.greeting
  if (content.suggested !== undefined) patch.suggested = content.suggested
  if ('overlay' in content) patch.overlay = content.overlay ?? null
  if ('newcomer' in content) patch.newcomer = content.newcomer ?? null
  session.set(patch)
  if (content.message) {
    // A sign-in or switch can be cancelled with a fist for 3 s (R2, R4).
    const isSwitch = data.trigger?.kind === 'user' && data.screen === 'home' && !!data.user_id
    useUi.getState().showToast({
      emoji: TRIGGER_EMOJI[data.trigger?.kind ?? 'manual'] ?? 'ℹ️', text: content.message,
      small: isSwitch ? '✊ cancel · 3s' : undefined,
      ms: isSwitch ? TIMING.signInCancelMs : undefined,
    })
  }

  if (data.action && data.action !== 'none') applyAction(navigate, data.action)
  // "back" moves through the UI's own history; its screen field is ignored (context-rules §3).
  if (data.action !== 'back') await navigateTo(navigate, data)
  if (content.first_visit) openOverlay(navigate, SCREENS.help.route)
}

export function useInputController() {
  const navigate = useNavigate()
  const { pathname } = useLocation()

  useEffect(() => {
    useSession.getState().set({ currentScreen: screenFromPath(pathname) })
    sendUiState()
  }, [pathname])

  useEffect(() => usePlayer.subscribe((p, prev) => {
    if (p.playing !== prev.playing || p.queue[p.index]?.id !== prev.queue[prev.index]?.id || p.contextId !== prev.contextId) sendUiState()
  }), [])

  useEffect(() => {
    const session = () => useSession.getState()
    const offs = [
      inputBus.subscribe('gesture_detected', ({ data }) => {
        session().set({ lastGesture: { name: data.gesture, mode: data.mode, at: Date.now() } })
        sound.click()
      }),
      inputBus.subscribe('mode_changed', ({ data }) => {
        if (session().mode === data.mode) return
        session().set({ mode: data.mode })
        useUi.getState().showToast({ emoji: MODES[data.mode].emoji, text: MODES[data.mode].toast })
      }),
      inputBus.subscribe('presence_changed', ({ data }) => session().set({ present: data.present })),
      inputBus.subscribe('user_discovered', ({ data }) =>
        session().set({ nearby: { ...session().nearby, [data.user_id]: data.rssi ?? null } })),
      inputBus.subscribe('user_lost', ({ data }) => {
        const { [data.user_id]: _gone, ...rest } = session().nearby
        session().set({ nearby: rest })
      }),
      // Phase IV camera messages: feedback on the tracking card only (the UI acts on load_content).
      inputBus.subscribe('face_identified', ({ data }) => session().set({
        face: { userId: data.user_id, gender: data.gender ?? null, ageBand: data.age_band ?? null, estimated: !!data.estimated },
      })),
      inputBus.subscribe('face_lost', () => session().set({ face: null })),
      inputBus.subscribe('emotion_changed', ({ data }) => session().set({ emotion: data.emotion })),
      inputBus.subscribe('object_detected', ({ data }) => session().set({ objects: { ...session().objects, [data.track_id]: data.label } })),
      inputBus.subscribe('object_lost', ({ data }) => {
        const { [data.track_id]: _gone, ...rest } = session().objects
        session().set({ objects: rest })
      }),
      inputBus.subscribe('object_gesture', ({ data }) => {
        useUi.getState().showToast({ emoji: '📦', text: `${data.label}: ${data.gesture.replace('_', ' ')}` })
      }),
      // R14 gaze: feedback only (heatmap samples, dwell highlight, attention).
      inputBus.subscribe('gaze_point', ({ data }) => addGazePoint(data.x, data.y)),
      inputBus.subscribe('calibration', ({ data }) => {
        if (data.phase === 'result') useGaze.getState().set({ calibrated: data.error_px != null, calibrationError: data.error_px ?? null })
      }),
      inputBus.subscribe('load_content', ({ data }, origin: Origin) => {
        if (origin === 'ws' && !useConnection.getState().contextLive) useConnection.getState().set({ contextLive: true })
        void applyLoadContent(navigate, data)
      }),
    ]
    return () => offs.forEach(off => off())
  }, [navigate])
}
