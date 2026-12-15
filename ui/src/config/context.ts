/**
 * Context timings and the time-of-day table (docs/context-rules.md R2–R8, Phase 1 §1.6–1.7).
 * The only place these numbers live.
 */
import type { TimeOfDay } from '../types'

export const TIMING = {
  /** R7a: dim after this long with nobody in front of the camera. */
  awayDimMs: 10_000,
  /** R7b: pause after this long. */
  awayPauseMs: 60_000,
  /** Phase 1 §1.7: fist within 3 s undoes the last change. */
  undoMs: 3_000,
  /** R3: how long the "X is nearby" prompt stays. */
  newcomerMs: 5_000,
  /** R2: "Phone found · ✊ cancel" window. */
  signInCancelMs: 3_000,
  /** Same retry interval as the Python modules' socket clients. */
  reconnectMs: 2_000,
  /** How long a recognised gesture glows in the tracking card and hint strip. */
  gestureFlashMs: 1_200,
  /** How long the volume panel stays after the last change. */
  volumeHudMs: 1_500,
  /** Plain action toasts ("Next: Glasshouse"). */
  toastMs: 2_200,
}

/** Percentage points per volume_up / volume_down. */
export const VOLUME_STEP = 10

/** Phase IV context timings (context-rules §8.2), same values as context/context_module.py. */
export const PHASE4_TIMING = {
  /** R13: the emotion tint changes at most this often. */
  emotionMinIntervalMs: 10_000,
  /** R13-C: happy this long while a song plays → add it to Happy Moments. */
  happyCreateMs: 5_000,
  /** R13-D: a skip within this long after an angry / disgusted face removes the song. */
  frownSkipMs: 10_000,
  /** R12: a phone in view this long pauses the music. */
  phonePauseMs: 2_000,
  /** R11b: the guest's data is deleted after no face for this long. */
  guestWipeMs: 20_000,
  /** R14: looking at one item this long moves the highlight there. */
  gazeDwellMs: 800,
}

/** R8-U: the mix renamed and refilled for each time band (mood of its songs). */
export const TIME_MIX: Record<string, { name: string; mood: string }> = {
  morning: { name: 'Morning Mix', mood: 'focus' },
  afternoon: { name: 'Afternoon Mix', mood: 'energetic' },
  evening: { name: 'Evening Mix', mood: 'calm' },
  night: { name: 'Night Mix', mood: 'dark' },
}

/** R8: greeting and suggested playlist by hour (local time). */
export const TIME_OF_DAY: { from: number; to: number; tod: TimeOfDay; greeting: string; playlist: string }[] = [
  { from: 5, to: 12, tod: 'morning', greeting: 'Good morning', playlist: 'Study Focus' },
  { from: 12, to: 18, tod: 'afternoon', greeting: 'Good afternoon', playlist: 'Workout' },
  { from: 18, to: 23, tod: 'evening', greeting: 'Good evening', playlist: 'Chill' },
  { from: 23, to: 29, tod: 'night', greeting: 'Good night', playlist: 'Late Night' },
]

/** Demo / Dev Simulator: pretend it is this hour (null = the real clock). */
let hourOverride: number | null = null
export const setHourOverride = (h: number | null) => { hourOverride = h }
export const currentHour = (date = new Date()) => hourOverride ?? date.getHours()

export function timeOfDay(date = new Date()) {
  const hour = currentHour(date)
  const h = hour < 5 ? hour + 24 : hour
  return TIME_OF_DAY.find(t => h >= t.from && h < t.to) ?? TIME_OF_DAY[2]
}
