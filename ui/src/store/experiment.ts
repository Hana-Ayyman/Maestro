/**
 * The running experiment session (docs/experiment/protocol.md). The experimenter drives it
 * with the keyboard (the participant only uses gestures / gaze):
 *   G = go (start the task)   E = mark an error   N = give up on this task
 * A task ends by itself when its success check passes, or after 120 s (unsuccessful).
 * Errors counted automatically: back / undo gestures used to correct (✊ / Z), undo uses;
 * plus the experimenter's E marks. Each trial goes to the backend (POST /experiments/trials)
 * and is also kept here for the CSV download when the backend is off.
 */
import { create } from 'zustand'
import { CONDITIONS, TASKS, TASK_LIMIT_MS, orderFor, type Condition } from '../config/experiment'
import { INTENT } from '../config/gestures'
import { inputBus } from '../input/inputBus'
import { makeMessage } from '../input/messages'
import { sendToServer } from '../input/wsAdapter'
import { remote } from '../services/http'
import { useGaze } from './gaze'
import { useSession } from './session'

export interface Trial {
  participant: string; condition: Condition; order: number; task: string
  start_ts: number; end_ts: number; errors: number; undo_count: number; success: boolean
}

type Phase = 'off' | 'ready' | 'running' | 'sus' | 'done'

interface ExperimentStore {
  phase: Phase
  participant: string
  order: Condition[]
  conditionIndex: number
  taskIndex: number
  startedAt: number
  errors: number
  undos: number
  trials: Trial[]
  sus: { participant: string; condition: Condition; answers: number[] }[]
  set: (patch: Partial<ExperimentStore>) => void
}

export const useExperiment = create<ExperimentStore>(set => ({
  phase: 'off', participant: '', order: [], conditionIndex: 0, taskIndex: 0, startedAt: 0, errors: 0, undos: 0,
  trials: [], sus: [],
  set: patch => set(patch),
}))

const ex = () => useExperiment.getState()
export const currentCondition = () => ex().order[ex().conditionIndex]
export const currentTask = () => TASKS[ex().taskIndex]

function applyCondition(c: Condition) {
  const mode = c === 'maestro' ? 'maestro' : 'hand'
  sendToServer(makeMessage('set_mode', 'ui', { mode }))
  useSession.getState().set({ mode })
  useGaze.getState().set({ adaptive: c === 'gaze', condition: c })
}

export function beginExperiment(n: number) {
  const participant = `P${String(n).padStart(2, '0')}`
  const order = orderFor(n)
  useExperiment.setState({ phase: 'ready', participant, order, conditionIndex: 0, taskIndex: 0, errors: 0, undos: 0 })
  applyCondition(order[0])
}

let checkTimer: ReturnType<typeof setInterval> | null = null
let taskState: Record<string, unknown> = {}

export async function startTask() {
  if (ex().phase !== 'ready') return
  await currentTask().setup()
  taskState = {}
  useExperiment.setState({ phase: 'running', startedAt: Date.now(), errors: 0, undos: 0 })
  checkTimer = setInterval(async () => {
    if (ex().phase !== 'running') return
    if (await currentTask().done(taskState)) return void finishTask(true)
    if (Date.now() - ex().startedAt > TASK_LIMIT_MS) void finishTask(false)
  }, 500)
}

export async function finishTask(success: boolean) {
  if (ex().phase !== 'running') return
  if (checkTimer) clearInterval(checkTimer)
  const s = ex()
  const trial: Trial = {
    participant: s.participant, condition: currentCondition(), order: s.conditionIndex + 1, task: currentTask().id,
    start_ts: s.startedAt / 1000, end_ts: Date.now() / 1000, errors: s.errors, undo_count: s.undos, success,
  }
  useExperiment.setState({ trials: [...s.trials, trial] })
  void remote('POST', '/experiments/trials', trial)
  await currentTask().cleanup()
  const lastTask = s.taskIndex === TASKS.length - 1
  useExperiment.setState(lastTask ? { phase: 'sus' } : { phase: 'ready', taskIndex: s.taskIndex + 1 })
}

export function submitSus(answers: number[]) {
  const s = ex()
  const row = { participant: s.participant, condition: currentCondition(), answers }
  useExperiment.setState({ sus: [...s.sus, row] })
  void remote('POST', '/experiments/sus', row)
  if (s.conditionIndex === s.order.length - 1) {
    useExperiment.setState({ phase: 'done' })
    useGaze.getState().set({ adaptive: true, condition: '' })
    return
  }
  useExperiment.setState({ phase: 'ready', conditionIndex: s.conditionIndex + 1, taskIndex: 0 })
  applyCondition(s.order[s.conditionIndex + 1])
}

export const markError = () => { if (ex().phase === 'running') useExperiment.setState({ errors: ex().errors + 1 }) }
/** Called by the controller when ✊ / Z ran an undo. */
export const noteUndo = () => { if (ex().phase === 'running') useExperiment.setState({ undos: ex().undos + 1 }) }

/** Back gestures during a task are corrections: count them as errors. */
export function startExperimentCounters(): () => void {
  const off = inputBus.subscribe('gesture_detected', ({ data }) => {
    if (ex().phase === 'running' && INTENT[data.gesture] === 'back') markError()
  })
  const onKey = (e: KeyboardEvent) => {
    if (ex().phase === 'off' || e.ctrlKey || e.metaKey || e.altKey) return
    const k = e.key.toLowerCase()
    if (k === 'g') void startTask()
    else if (k === 'e') markError()
    else if (k === 'n') void finishTask(false)
  }
  window.addEventListener('keydown', onKey)
  return () => { off(); window.removeEventListener('keydown', onKey) }
}

export const conditionLabel = (c: Condition | undefined) => (c ? CONDITIONS[c].label : '')

export function trialsCsv(trials: Trial[]) {
  const head = 'participant,condition,order,task,start_ts,end_ts,duration_s,errors,undo_count,success'
  return [head, ...trials.map(t => [t.participant, t.condition, t.order, t.task, t.start_ts, t.end_ts,
    (t.end_ts - t.start_ts).toFixed(3), t.errors, t.undo_count, t.success ? 1 : 0].join(','))].join('\n')
}
