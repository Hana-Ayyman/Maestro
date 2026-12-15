/**
 * Presets for /gallery: each puts the real app into one screen or state of the gallery
 * (#1a–#22), so the gallery shows live thumbnails of exactly what runs. Open one full-size
 * with /?demo=<id>. Presets set the stores directly (as messages would) and keep
 * time-limited feedback (toasts, volume panel, gesture glow) on screen so it can be seen.
 */
import type { NavigateFunction } from 'react-router-dom'
import { MODES, type GestureName } from '../config/gestures'
import { setHourOverride, timeOfDay } from '../config/context'
import { themeFor, type AgeBand, type Emotion, type Gender } from '../config/themes'
import { useTheme } from '../store/theme'
import { useSearchQuery } from './Search'
import * as api from '../services/api'
import { useConnection } from '../store/connection'
import { useFocus, type Direction } from '../store/focus'
import { usePlayer } from '../store/player'
import { useSession } from '../store/session'
import { useUi } from '../store/ui'
import type { UserId } from '../types'

export interface Demo {
  id: string
  n: number
  label: string
  run: (navigate: NavigateFunction) => Promise<void>
}

const FOREVER = 1e8 // ms; well under setTimeout's limit
const pause = (ms: number) => new Promise(r => setTimeout(r, ms))

async function signIn(userId: UserId = 'U2', phones: UserId[] = ['U2']) {
  const tod = timeOfDay()
  useSession.getState().set({
    activeUserId: userId, greeting: tod.greeting, suggested: tod.playlist,
    nearby: Object.fromEntries(phones.map(p => [p, p === 'U2' ? -61 : -70])),
  })
  await usePlayer.getState().loadFavorites()
}

async function playChill(index = 1) {
  const chill = await api.getPlaylist('U2', 'U2-chill')
  if (chill) usePlayer.getState().playQueue(chill.songs, index, 'Chill')
  usePlayer.setState({ positionSec: 72 })
}

/** Navigate and wait for the screen's data (120 ms latency) and its starting highlight. */
async function go(navigate: NavigateFunction, path: string, settle = 1000) {
  navigate(path)
  await pause(settle)
}

const move = async (dir: Direction, times = 1) => {
  for (let i = 0; i < times; i++) { useFocus.getState().move(dir); await pause(60) }
}
const select = () => useFocus.getState().select()
const keepToast = (emoji: string, text: string, small?: string, undo = false) =>
  useUi.setState({ toast: { id: 999, emoji, text, small, until: Date.now() + FOREVER, ms: undo ? 60_000 : FOREVER, undo: undo ? () => {} : undefined } })
const keepVolumePanel = () => useUi.setState({ volumeHudUntil: Date.now() + FOREVER })
const glow = (name: GestureName) => useSession.getState().set({ lastGesture: { name, mode: useSession.getState().mode, at: Date.now() + FOREVER } })

const overlay = (navigate: NavigateFunction, path: string) => {
  const { pathname } = window.location
  navigate(path, { state: { background: { pathname, search: '', hash: '', state: null, key: 'demo' } } })
}

/** Phase IV: put the app in one context theme (context-rules §8.3), as load_content.content.theme would. */
async function themed(nav: NavigateFunction, o: { hour: number; user?: UserId; gender?: Gender | null; emotion?: Emotion; object?: string; ageBand?: AgeBand; path?: string }) {
  setHourOverride(o.hour)
  const user = o.user ?? 'U2'
  await signIn(user, user === 'guest' ? [] : [user])
  useSession.getState().set({ emotion: o.emotion ?? null, objects: o.object ? { 4: o.object } : {},
    face: { userId: user === 'guest' ? 'unknown' : user, gender: o.gender ?? null, ageBand: o.ageBand ?? 'adult', estimated: user === 'guest' } })
  useTheme.getState().setTheme(themeFor({ hour: o.hour, gender: o.gender ?? null, emotion: o.emotion ?? null, object: o.object ?? null, ageBand: o.ageBand ?? null }))
  if (o.emotion === 'happy') useSession.getState().set({ suggested: 'Happy Moments' })
  if (o.path?.startsWith('/now')) await playChill()
  await go(nav, o.path ?? '/home')
}

export const DEMOS: Demo[] = [
  { id: '1a', n: 1, label: 'Default (Hana’s phone nearby)', run: async nav => { useSession.getState().set({ nearby: { U2: -61 } }); await go(nav, '/users') } },
  { id: '1b', n: 1, label: 'Phone found · ✊ cancel', run: async nav => { useSession.getState().set({ nearby: { U2: -61 } }); await go(nav, '/users'); keepToast('📶', 'Phone found: Hana', '✊ cancel · 3s') } },
  { id: '1c', n: 1, label: 'Nobody nearby', run: async nav => { await go(nav, '/users') } },
  { id: '2a', n: 2, label: 'Default (time-of-day pick highlighted)', run: async nav => { await signIn(); await go(nav, '/home') } },
  { id: '2b', n: 2, label: 'Newcomer prompt', run: async nav => { await signIn('U2', ['U2', 'U3']); await go(nav, '/home'); useSession.getState().set({ newcomer: 'U3' }) } },
  { id: '3a', n: 3, label: 'Playing', run: async nav => { await signIn(); await playChill(); await go(nav, '/now-playing') } },
  { id: '3b', n: 3, label: 'Volume panel', run: async nav => { await signIn(); await playChill(); usePlayer.setState({ volume: 74 }); await go(nav, '/now-playing'); keepVolumePanel(); keepToast('🔊', 'Volume 74%'); glow('point_up') } },
  { id: '3c', n: 3, label: 'Liked · ✊ Undo', run: async nav => { await signIn(); await playChill(); await go(nav, '/now-playing'); await usePlayer.getState().setLiked(true); keepToast('💜', '“Neon Tides” added to Favorites', '✊ Undo · 3s', true); glow('thumb_up') } },
  { id: '4a', n: 4, label: 'Typing', run: async nav => { await signIn(); useSearchQuery.getState().set(''); await go(nav, '/search') } },
  { id: '4b', n: 4, label: 'Results', run: async nav => { await signIn(); useSearchQuery.getState().set('mi'); await go(nav, '/search', 900) } },
  { id: '4c', n: 4, label: 'Loading', run: async nav => { await signIn(); api.setLatency(FOREVER); useSearchQuery.getState().set('mid'); await go(nav, '/search') } },
  { id: '4d', n: 4, label: 'No results', run: async nav => { await signIn(); useSearchQuery.getState().set('xyz'); await go(nav, '/search', 900) } },
  { id: '5', n: 5, label: 'Playlists tab', run: async nav => { await signIn(); await go(nav, '/library', 900) } },
  { id: '6a', n: 6, label: 'Default (Play all highlighted)', run: async nav => { await signIn(); await playChill(); await go(nav, '/playlist/U2-chill') } },
  { id: '6b', n: 6, label: 'Row highlighted', run: async nav => { await signIn(); await playChill(); await go(nav, '/playlist/U2-chill'); await move('down', 3); glow('point_down') } },
  { id: '6c', n: 6, label: 'Added to Favorites · ✊ Undo', run: async nav => { await signIn(); await playChill(); await go(nav, '/playlist/U2-chill'); await move('down', 3); await move('right'); keepToast('💜', '“Glasshouse” added to Favorites', '✊ Undo · 3s', true) } },
  { id: '6d', n: 6, label: 'Delete confirmation', run: async nav => { await signIn(); await go(nav, '/playlist/U2-road-trip'); useFocus.getState().setFocus('pl-delete'); select() } },
  { id: '7a', n: 7, label: 'Choosing', run: async nav => { await signIn(); await playChill(); await go(nav, '/playlist/U2-chill'); overlay(nav, '/add-to-playlist/s4'); await pause(700); await move('down', 2) } },
  { id: '7b', n: 7, label: 'Naming a new playlist', run: async nav => { await signIn(); await go(nav, '/playlist/U2-chill'); overlay(nav, '/add-to-playlist/s4'); await pause(700); select(); await pause(300); for (const k of ['S', 'U', 'N']) { await pause(10); useFocus.getState().setFocus(`name-key-${k}`); select() } } },
  { id: '7c', n: 7, label: 'Added · ✊ Undo', run: async nav => { await signIn(); await playChill(); await go(nav, '/playlist/U2-chill'); keepToast('✅', 'Added to Study Focus', '✊ Undo · 3s', true) } },
  { id: '8a', n: 8, label: 'Hand mode', run: async nav => { await signIn(); await go(nav, '/home'); overlay(nav, '/help'); await pause(500) } },
  { id: '8b', n: 8, label: 'Maestro mode', run: async nav => { await signIn(); useSession.getState().set({ mode: 'maestro' }); await go(nav, '/home'); overlay(nav, '/help'); await pause(500) } },
  { id: '9', n: 9, label: 'Gesture just recognised', run: async nav => { await signIn(); await playChill(); await go(nav, '/home'); glow('thumb_up') } },
  { id: '10', n: 10, label: 'Chip glowing (Prev / Next)', run: async nav => { await signIn(); await playChill(); await go(nav, '/now-playing'); glow('thumb_right') } },
  { id: '11', n: 11, label: 'Song playing', run: async nav => { await signIn(); await playChill(3); await go(nav, '/library') } },
  { id: '12', n: 12, label: 'Sidebar item highlighted', run: async nav => { await signIn(); await go(nav, '/library'); useFocus.getState().setFocus('side-library') } },
  { id: '13', n: 13, label: 'Undo toast', run: async nav => { await signIn(); await go(nav, '/home'); keepToast('🗑️', 'Deleted “Road Trip”', '✊ Undo · 3s', true) } },
  { id: '14', n: 14, label: 'Volume panel on any screen', run: async nav => { await signIn(); await playChill(); usePlayer.setState({ volume: 54 }); await go(nav, '/library'); keepVolumePanel(); glow('point_down') } },
  { id: '15', n: 15, label: 'Highlight on a tile', run: async nav => { await signIn(); await go(nav, '/library', 900); await move('right', 2) } },
  { id: '16', n: 16, label: 'Away: paused', run: async nav => { await signIn(); await playChill(); usePlayer.setState({ playing: false }); await go(nav, '/home'); useSession.getState().set({ overlay: 'away', present: false }) } },
  { id: '17', n: 17, label: 'Newcomer prompt', run: async nav => { await signIn('U2', ['U2', 'U3']); await playChill(); await go(nav, '/now-playing'); useSession.getState().set({ newcomer: 'U3' }) } },
  { id: '18', n: 18, label: 'Switched to Maestro mode', run: async nav => { await signIn(); useSession.getState().set({ mode: 'maestro' }); await go(nav, '/home'); keepToast(MODES.maestro.emoji, MODES.maestro.toast); glow('circle') } },
  { id: '19', n: 19, label: 'Confirm 👍 / ✊', run: async nav => { await signIn(); await go(nav, '/playlist/U2-throwbacks'); useFocus.getState().setFocus('pl-delete'); select() } },
  { id: '20', n: 20, label: 'Server not reached', run: async nav => { await signIn(); await go(nav, '/home'); useConnection.getState().set({ bridge: 'open', server: false, contextLive: true }) } },
  { id: '21', n: 21, label: 'Empty states (Guest Home)', run: async nav => { await signIn('guest', []); await go(nav, '/home', 900) } },
  { id: '22', n: 22, label: 'Loading skeletons', run: async nav => { await signIn(); api.setLatency(FOREVER); await go(nav, '/home') } },
  { id: '6e', n: 6, label: 'Rename playlist (Phase IV · Update)', run: async nav => { await signIn(); await go(nav, '/playlist/U2-chill'); useFocus.getState().setFocus('pl-rename'); select() } },
  // Phase IV: context themes. Every context changes the look as well as the content (context-rules §8.3).
  ...([['morning', 8], ['afternoon', 14], ['evening', 20], ['night', 1]] as const).flatMap(([band, hour], i) => [
    { id: `23${'abcdefgh'[i * 2]}`, n: 23, label: `${band} · female (Hana)`, run: (nav: NavigateFunction) => themed(nav, { hour, user: 'U2', gender: 'female' }) },
    { id: `23${'abcdefgh'[i * 2 + 1]}`, n: 23, label: `${band} · male (Adel)`, run: (nav: NavigateFunction) => themed(nav, { hour, user: 'U1', gender: 'male' }) },
  ]),
  ...(['happy', 'sad', 'angry', 'surprise', 'neutral'] as const).map((emotion, i) => ({
    id: `24${'abcde'[i]}`, n: 24, label: `${emotion} (evening, Hana)`,
    run: (nav: NavigateFunction) => themed(nav, { hour: 20, user: 'U2', gender: 'female', emotion, path: i === 0 ? '/now-playing' : '/home' }),
  })),
  { id: '25a', n: 25, label: 'Cup → Study Focus, coffee tint', run: nav => themed(nav, { hour: 8, user: 'U2', gender: 'female', object: 'cup', path: '/playlist/U2-study-focus' }) },
  { id: '25b', n: 25, label: 'Bottle → Workout, energetic tint', run: nav => themed(nav, { hour: 14, user: 'U1', gender: 'male', object: 'bottle', path: '/playlist/U1-workout' }) },
  { id: '25c', n: 25, label: 'Unknown face 60+ → large guest theme', run: nav => themed(nav, { hour: 8, user: 'guest', gender: 'male', ageBand: 'senior' }) },
  { id: '25d', n: 25, label: 'Unknown woman → rose guest theme', run: nav => themed(nav, { hour: 20, user: 'guest', gender: 'female' }) },
]
