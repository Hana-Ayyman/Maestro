/**
 * docs/context-rules.md, run in the browser. Stands in for Marwan's context module so the
 * UI works with no Python running, and so the demo still works if that module is late.
 * It switches itself off as soon as a real load_content arrives from the server.
 *
 * Input: gesture_detected, user_discovered, user_lost, presence_changed (from any origin).
 * Output: load_content on the bus, origin 'local', exactly as the server would send it.
 */
import { TIMING, timeOfDay } from '../config/context'
import { INTENT, actionFor } from '../config/gestures'
import { GUEST, USERS } from '../mocks/users'
import * as api from '../services/api'
import { useConnection } from '../store/connection'
import { useSession } from '../store/session'
import type { UserId } from '../types'
import { inputBus } from './inputBus'
import { makeMessage, type LoadContentMsg } from './messages'

const nameOf = (id: UserId | null) => (id === 'guest' ? GUEST.name : USERS.find(u => u.id === id)?.name ?? id ?? '')
const enabled = () => !useConnection.getState().contextLive
const session = () => useSession.getState()

function emit(data: LoadContentMsg['data']) {
  inputBus.publish(makeMessage('load_content', 'context', data), 'local')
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

  const offs = [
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

  return () => {
    offs.forEach(off => off())
    clearNewcomer(false)
    awayTimers.forEach(clearTimeout)
  }
}
