/**
 * Gaze (Phase IV rubric item *Gaze Tracking Heatmap & Adaptive interface*, rule R14).
 *
 * gaze_point messages (stage pixels, 1440 x 900, ~15 Hz) arrive from the gesture process
 * once the user has calibrated on /calibrate. They are feedback only, like gestures:
 *   - every point is kept as a heatmap sample (per user, screen and experiment condition)
 *     and sent to the backend in batches (POST /gaze/samples);
 *   - when adaptive gaze is on: the item looked at grows (data-gazed), a dwell of 0.8 s
 *     moves the highlight there, and attention per item is summed so Home can order its
 *     quick picks by it.
 */
import { create } from 'zustand'
import { PHASE4_TIMING } from '../config/context'
import { remote } from '../services/http'
import { focusAt } from './focus'
import { useSession } from './session'

export interface GazeSample { user: string; screen: string; condition: string; x: number; y: number; ts: number }

interface GazeStore {
  /** A calibration finished, or points are arriving (the module only sends them once calibrated). */
  calibrated: boolean
  calibrationError: number | null
  /** R14 on: dwell moves the highlight. Off during the hand / Maestro experiment conditions. */
  adaptive: boolean
  /** Live heat layer over the app (off by default; never drawn during an experiment). */
  heat: boolean
  last: { x: number; y: number; at: number } | null
  /** Focus id under the gaze right now, and since when. */
  gazedId: string | null
  gazedSince: number
  /** ms of attention per focus id, per user (R14: Home orders quick picks by it). */
  attention: Record<string, Record<string, number>>
  /** Experiment condition the samples are labelled with ('' outside the experiment). */
  condition: string
  samples: GazeSample[]
  set: (patch: Partial<GazeStore>) => void
}

export const useGaze = create<GazeStore>(set => ({
  calibrated: false, calibrationError: null, adaptive: true, heat: false, last: null,
  gazedId: null, gazedSince: 0, attention: {}, condition: '', samples: [],
  set: patch => set(patch),
}))

const MAX_SAMPLES = 50_000
let unsent: GazeSample[] = []

/** A gaze point in stage pixels. */
export function addGazePoint(x: number, y: number, now = Date.now()) {
  const g = useGaze.getState()
  const s = useSession.getState()
  const sample = { user: s.activeUserId ?? 'none', screen: s.currentScreen ?? 'none', condition: g.condition, x, y, ts: now / 1000 }
  unsent.push(sample)
  const samples = g.samples.length >= MAX_SAMPLES ? [...g.samples.slice(-MAX_SAMPLES / 2), sample] : [...g.samples, sample]

  // What is being looked at, and for how long.
  const id = focusAt(x, y)
  let { gazedId, gazedSince, attention } = g
  if (gazedId && g.last) {
    const user = sample.user
    const add = Math.min(now - g.last.at, 200)
    attention = { ...attention, [user]: { ...(attention[user] ?? {}), [gazedId]: (attention[user]?.[gazedId] ?? 0) + add } }
  }
  if (id !== gazedId) { gazedId = id; gazedSince = now }
  else if (id && g.adaptive && now - gazedSince >= PHASE4_TIMING.gazeDwellMs) focusAt(x, y, true)   // R14 dwell
  useGaze.setState({ calibrated: true, last: { x, y, at: now }, samples, gazedId, gazedSince, attention })
}

/** Attention (ms) per focus id for this user. */
export const attentionFor = (user: string | null) => useGaze.getState().attention[user ?? 'none'] ?? {}

export function startGazeUpload(): () => void {
  const timer = setInterval(async () => {
    if (!unsent.length) return
    const batch = unsent
    unsent = []
    if ((await remote('POST', '/gaze/samples', batch)) === undefined) unsent = batch.slice(-5000).concat(unsent)
  }, 5000)
  return () => clearInterval(timer)
}
