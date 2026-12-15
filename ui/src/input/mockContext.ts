/**
 * docs/context-rules.md, run in the browser. Stands in for Marwan's context module so the
 * UI works with no Python running, and so the demo still works if that module is late.
 * It switches itself off as soon as a real load_content arrives from the server.
 *
 * Input: gesture_detected, user_discovered, user_lost, presence_changed (from any origin).
 * Output: load_content on the bus, origin 'local', exactly as the server would send it.
 */
import { PHASE4_TIMING, TIME_MIX, TIMING, currentHour, timeOfDay } from '../config/context'
import { themeFor, type AgeBand, type Emotion, type Gender } from '../config/themes'
import { INTENT, actionFor } from '../config/gestures'
import { GUEST, USERS } from '../mocks/users'
import * as api from '../services/api'
import { useConnection } from '../store/connection'
import { usePlayer } from '../store/player'
import { useSession } from '../store/session'
import type { UserId } from '../types'
import { inputBus } from './inputBus'
import { makeMessage, type LoadContentMsg } from './messages'

const nameOf = (id: UserId | null) => (id === 'guest' ? GUEST.name : USERS.find(u => u.id === id)?.name ?? id ?? '')
const enabled = () => !useConnection.getState().contextLive
const session = () => useSession.getState()

/** Phase IV context that shapes the theme (context-rules §8.3). */
const ctx = {
  emotion: null as Emotion | null,
  object: null as string | null,
  /** Estimated by the face module for a guest. */
  guestGender: null as Gender | null,
  guestAge: null as AgeBand | null,
}

function userProfile(id: UserId | null) {
  if (!id || id === 'guest') return { gender: ctx.guestGender, ageBand: ctx.guestAge }
  const u = USERS.find(x => x.id === id)
  return { gender: u?.gender ?? null, ageBand: u?.ageBand ?? null }
}

export function currentTheme(userId: UserId | null = session().activeUserId) {
  const { gender, ageBand } = userProfile(userId)
  return themeFor({ hour: currentHour(), gender, ageBand, emotion: ctx.emotion, object: ctx.object })
}

/** Every load_content carries the theme for its user (context-rules §8.3). */
function emit(data: LoadContentMsg['data']) {
  const user = data.user_id !== undefined ? data.user_id : session().activeUserId
  const content = { ...(data.content ?? {}), theme: currentTheme(user ?? null), emotion: ctx.emotion, object: ctx.object }
  inputBus.publish(makeMessage('load_content', 'context', { ...data, content }), 'local')
}

export function startMockContext(): () => void {
  let newcomer: { id: UserId; timer: ReturnType<typeof setTimeout> } | null = null
  /** R2 / R4: the last sign-in or switch, which a fist within 3 s cancels. */
  let lastSwitch: { prev: UserId | null; at: number } | null = null
  let awayTimers: ReturnType<typeof setTimeout>[] = []
  let pausedByAway = false
  /** A sign-in in flight (signIn awaits the visited check), so a second phone arriving
   *  at the same moment becomes a newcomer instead of signing in too. */
  let signingIn: UserId | null = null

  const here = (extra: Partial<LoadContentMsg['data']>): LoadContentMsg['data'] =>
    ({ screen: session().currentScreen ?? 'users', user_id: session().activeUserId, action: 'none', content: {}, ...extra })

  const clearNewcomer = (announce: boolean) => {
    if (!newcomer) return
    clearTimeout(newcomer.timer)
    newcomer = null
    if (announce) emit(here({ content: { newcomer: null } }))
  }

  /** R2 / R4 / R5: Home for this user, with R8's time-of-day greeting and suggestion. */
  async function signIn(id: UserId, message: string, prev: UserId | null) {
    const tod = timeOfDay()
    signingIn = id
    const visited = await api.hasVisited(id)
    signingIn = null
    lastSwitch = { prev, at: Date.now() }
    emit({
      screen: 'home', user_id: id, action: 'none',
      content: { greeting: tod.greeting, suggested: tod.playlist, message, first_visit: !visited },
      trigger: { kind: 'user', value: id },
    })
  }

  // R13-D must see the song that was playing *before* the skip is applied, so its gesture
  // handler is subscribed first (the handler itself is set in the Phase IV section below).
  let beforeGesture: ((gesture: string) => void) | null = null
  const offFirst = inputBus.subscribe('gesture_detected', ({ data }) => beforeGesture?.(data.gesture))

  const offs: (() => void)[] = [offFirst,
    inputBus.subscribe('user_discovered', ({ data }) => {
      if (!enabled()) return
      const active = session().activeUserId ?? signingIn
      if (!active) return void signIn(data.user_id, `Phone found: ${nameOf(data.user_id)}`, null)
      if (data.user_id === active) return
      // R3: someone else arrives. Controls stay with the active user.
      clearNewcomer(false)
      newcomer = { id: data.user_id, timer: setTimeout(() => clearNewcomer(true), TIMING.newcomerMs) }
      emit(here({ content: { newcomer: data.user_id }, trigger: { kind: 'user', value: data.user_id } }))
    }),

    inputBus.subscribe('user_lost', ({ data }) => {
      if (!enabled()) return
      if (newcomer?.id === data.user_id) clearNewcomer(true)
      const active = session().activeUserId
      if (data.user_id !== active) return
      // R5: the active user's phone left.
      const others = Object.entries(session().nearby)
        .filter(([id]) => id !== data.user_id)
        .sort(([, a], [, b]) => (b ?? -999) - (a ?? -999))
      if (others.length) {
        const [next] = others[0]
        void signIn(next, `${nameOf(active)} left. Switched to ${nameOf(next)}`, active)
      } else {
        emit({ screen: 'users', user_id: null, action: 'pause', content: { message: `Paused. ${nameOf(active)}'s phone left.` }, trigger: { kind: 'user', value: data.user_id } })
      }
    }),

    inputBus.subscribe('presence_changed', ({ data }) => {
      if (!enabled()) return
      awayTimers.forEach(clearTimeout)
      awayTimers = []
      if (!data.present) {
        // R7a / R7b: dim at 10 s, pause at 60 s.
        awayTimers.push(setTimeout(() => emit(here({ content: { overlay: 'away' }, trigger: { kind: 'presence', value: 'absent' } })), TIMING.awayDimMs))
        awayTimers.push(setTimeout(() => {
          pausedByAway = true
          emit(here({ action: 'pause', content: { overlay: 'away' }, trigger: { kind: 'presence', value: 'absent' } }))
        }, TIMING.awayPauseMs))
      } else {
        // R7c: brighten; the next open palm / circle resumes.
        emit(here({ content: { overlay: null }, trigger: { kind: 'presence', value: 'present' } }))
      }
    }),

    inputBus.subscribe('gesture_detected', ({ data }) => {
      if (!enabled()) return
      const intent = INTENT[data.gesture]
      const trigger = { kind: 'gesture' as const, value: data.gesture }

      if (intent === 'back' && lastSwitch && Date.now() - lastSwitch.at < TIMING.signInCancelMs) {
        const { prev } = lastSwitch
        lastSwitch = null
        if (prev) return void signIn(prev, `Back to ${nameOf(prev)}`, null)
        return emit({ screen: 'users', user_id: null, action: 'none', content: { message: 'Sign-in cancelled' }, trigger })
      }
      if (intent === 'yes' && newcomer) {
        const { id } = newcomer
        clearNewcomer(false)
        return void signIn(id, `Switched to ${nameOf(id)}`, session().activeUserId)
      }

      let action = actionFor(session().currentScreen, intent)
      if (action === 'play_pause' && pausedByAway) {
        action = 'resume'
        pausedByAway = false
      }
      emit(here({ action, trigger }))
    }),
  ]

  // ---- Phase IV: face, objects, emotion, object gestures, time band (context-rules §8.2) ----
  let emotionShownAt = 0
  let pendingEmotion: ReturnType<typeof setTimeout> | null = null
  let happyTimer: ReturnType<typeof setTimeout> | null = null
  let lastAngryAt = 0
  let phoneTimer: ReturnType<typeof setTimeout> | null = null
  let guestTimer: ReturnType<typeof setTimeout> | null = null
  let band = timeOfDay().tod
  const happySongs = new Set<string>()
  const trackNow = () => {
    const p = usePlayer.getState()
    const song = p.current()
    return song && p.playing ? { song, playlistId: p.contextId } : null
  }
  const uid = () => session().activeUserId

  /** R13-C (Create): happy for 5 s while a song plays → Happy Moments. */
  async function createHappyMoment() {
    const t = trackNow()
    const user = uid()
    if (!t || !user || user === 'guest' || happySongs.has(t.song.id)) return
    happySongs.add(t.song.id)
    const list = (await api.findPlaylistByName(user, 'Happy Moments')) ?? (await api.createPlaylist(user, 'Happy Moments', 3))
    if (!list) return
    await api.addSongToPlaylist(user, list.id, t.song.id)
    emit(here({
      content: { refresh: true, toast: { emoji: '😊', text: `You seem to enjoy this. Added to Happy Moments`, undo: { op: 'remove_song', playlist_id: list.id, song_id: t.song.id } } },
      trigger: { kind: 'emotion', value: 'happy' },
    }))
  }

  /** R13: apply an emotion (tint + suggestion), at most once per 10 s. */
  function showEmotion(e: Emotion) {
    ctx.emotion = e
    emotionShownAt = Date.now()
    const suggested = { happy: 'Happy Moments', sad: 'Comfort', angry: 'Calm', disgust: 'Calm' }[e as string]
    emit(here({ content: suggested ? { suggested } : {}, trigger: { kind: 'emotion', value: e } }))
  }

  /** R8-U (Update): rename and refill the mix when the time band changes. */
  async function refreshTimeMix() {
    const user = uid()
    if (!user || user === 'guest') return
    const mix = TIME_MIX[timeOfDay().tod]
    const lists = await api.getPlaylists(user)
    const target = lists.find(p => p.name === 'Daily Mix 1' || Object.values(TIME_MIX).some(m => m.name === p.name))
    if (!target) return
    await api.renamePlaylist(user, target.id, mix.name)
    await api.setPlaylistSongs(user, target.id, await api.songsByMood(mix.mood))
    emit(here({ content: { refresh: true, message: `${mix.name} is ready` }, trigger: { kind: 'time', value: timeOfDay().tod } }))
  }
  const bandTimer = setInterval(() => {
    const now = timeOfDay().tod
    if (now !== band && enabled()) {
      band = now
      const user = uid()
      if (user && user !== 'guest') void refreshTimeMix()
      else emit(here({ trigger: { kind: 'time', value: now } }))
    }
  }, 1000)

  beforeGesture = gesture => {
    // R13-D (Delete): a skip within 10 s of an angry face offers to remove the song;
    // the user confirms (heuristic evaluation fix, H5 error prevention).
    if (!enabled() || INTENT[gesture as keyof typeof INTENT] !== 'right' || session().currentScreen !== 'now_playing') return
    const t = trackNow()
    const user = uid()
    if (!t?.playlistId || !user || user === 'guest' || Date.now() - lastAngryAt > PHASE4_TIMING.frownSkipMs) return
    lastAngryAt = 0
    emit(here({
      content: { confirm: { op: 'remove_song', playlist_id: t.playlistId, song_id: t.song.id, text: `Remove "${t.song.title}" from ${usePlayer.getState().contextLabel ?? 'the playlist'}?` } },
      trigger: { kind: 'emotion', value: 'angry' },
    }))
  }

  offs.push(
    // R10 / R11: the face signs in (or a guest), R10b: face confirms the phone.
    inputBus.subscribe('face_identified', ({ data }) => {
      if (!enabled()) return
      if (guestTimer) clearTimeout(guestTimer)
      guestTimer = null
      const known = data.user_id !== 'unknown' && USERS.some(u => u.id === data.user_id)
      if (!known) {
        ctx.guestGender = data.gender ?? null
        ctx.guestAge = data.age_band ?? null
      }
      const id = known ? data.user_id : 'guest'
      const active = session().activeUserId
      if (!active) {
        const tod = timeOfDay()
        return emit({
          screen: 'home', user_id: id, action: 'none',
          content: { greeting: tod.greeting, suggested: tod.playlist, message: known ? `Face recognised: ${nameOf(id)}` : 'Welcome, guest' },
          trigger: { kind: 'face', value: id },
        })
      }
      if (active === id) {
        emit(here({ content: { identity: { user_id: id, face: true, phone: id in session().nearby } }, trigger: { kind: 'face', value: id } }))
      }
    }),
    inputBus.subscribe('face_lost', ({ data }) => {
      if (!enabled() || session().activeUserId !== 'guest' || data.user_id !== 'unknown') return
      // R11b (Delete): the guest's data goes when they have been gone 20 s.
      guestTimer = setTimeout(async () => {
        await api.wipeGuest()
        ctx.guestGender = null
        ctx.guestAge = null
        emit({ screen: 'users', user_id: null, action: 'pause', content: { refresh: true, message: 'Guest left. Their session data was deleted.' }, trigger: { kind: 'face', value: 'unknown' } })
      }, PHASE4_TIMING.guestWipeMs)
    }),
    // R12: objects open content and tint the theme; a phone in view pauses.
    inputBus.subscribe('object_detected', ({ data }) => {
      if (!enabled() || !uid()) return
      if (data.label === 'cell phone') {
        if (phoneTimer) clearTimeout(phoneTimer)
        phoneTimer = setTimeout(() => {
          if (usePlayer.getState().playing) emit(here({ action: 'pause', content: { message: 'Phone call? Paused' }, trigger: { kind: 'object', value: 'cell phone' } }))
        }, PHASE4_TIMING.phonePauseMs)
        return
      }
      const playlist = { cup: 'Study Focus', bottle: 'Workout' }[data.label]
      if (!playlist) return
      ctx.object = data.label
      emit({ screen: 'playlist', user_id: uid(), action: 'none', content: { playlist, message: `${data.label === 'cup' ? '☕' : '🥤'} ${playlist}` }, trigger: { kind: 'object', value: data.label } })
    }),
    inputBus.subscribe('object_lost', ({ data }) => {
      if (!enabled()) return
      if (data.label === 'cell phone' && phoneTimer) clearTimeout(phoneTimer)
      if (ctx.object === data.label) {
        ctx.object = null
        emit(here({ trigger: { kind: 'object', value: `${data.label} gone` } }))
      }
    }),
    // R16: a shape drawn with an object = the same action as the arm gesture.
    inputBus.subscribe('object_gesture', ({ data }) => {
      if (!enabled() || !uid()) return
      const intent = INTENT[data.gesture]
      if (intent) emit(here({ action: actionFor(session().currentScreen, intent), trigger: { kind: 'object', value: `${data.label}:${data.gesture}` } }))
    }),
    // R13: emotion tint + suggestion (rate-limited), Create on happy, Delete on frown + skip.
    inputBus.subscribe('emotion_changed', ({ data }) => {
      if (!enabled()) return
      const e = data.emotion
      if (e === 'angry' || e === 'disgust') lastAngryAt = Date.now()
      if (happyTimer) clearTimeout(happyTimer)
      happyTimer = e === 'happy' ? setTimeout(() => void createHappyMoment(), PHASE4_TIMING.happyCreateMs) : null
      if (pendingEmotion) clearTimeout(pendingEmotion)
      const wait = emotionShownAt + PHASE4_TIMING.emotionMinIntervalMs - Date.now()
      if (wait <= 0) showEmotion(e)
      else pendingEmotion = setTimeout(() => showEmotion(e), wait)
    }),
  )

  return () => {
    offs.forEach(off => off())
    clearNewcomer(false)
    awayTimers.forEach(clearTimeout)
    clearInterval(bandTimer)
    for (const t of [pendingEmotion, happyTimer, phoneTimer, guestTimer]) if (t) clearTimeout(t)
  }
}
