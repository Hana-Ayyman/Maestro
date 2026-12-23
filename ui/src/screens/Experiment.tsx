/**
 * /experiment: set up a participant's session (docs/experiment/protocol.md). Enter the
 * participant number; the condition order comes from the Latin square. "Start" resets the
 * music data on the backend, signs in the experiment profile and opens Home with the
 * experiment panel. "Continue" picks up a session that was open when the app closed.
 * Results: everything the backend has saved, or this browser's copy when it is off.
 */
import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { CONDITIONS, EXPERIMENT_USER, TASKS, orderFor } from '../config/experiment'
import { DEFAULT_THEME } from '../config/themes'
import { signInLocally } from '../input/controller'
import { BACKEND_URL, remote } from '../services/http'
import { beginExperiment, resumeExperiment, trialsCsv, useExperiment } from '../store/experiment'
import { useTheme } from '../store/theme'

export function Experiment() {
  const navigate = useNavigate()
  const { trials, sus, phase, participant, unsent, paused, order, conditionIndex, taskIndex } = useExperiment()
  const [n, setN] = useState(1)
  const [status, setStatus] = useState('')
  /** Rows of the backend's CSVs; null while it is off. */
  const [saved, setSaved] = useState<{ trials: string[][]; sus: string[][] } | null>(null)
  useEffect(() => {
    const rows = async (file: string) => {
      const r = await fetch(`${BACKEND_URL}/experiments/${file}`)
      if (!r.ok) throw new Error(file)
      return (await r.text()).trim().split('\n').slice(1).map(l => l.split(','))
    }
    Promise.all([rows('trials.csv'), rows('sus.csv')]).then(([t, s]) => setSaved({ trials: t, sus: s }), () => setSaved(null))
  }, [unsent.length])

  const start = async (begin: () => void) => {
    const reset = await remote('POST', '/admin/reset').catch(() => null)
    setStatus(reset === undefined ? 'Backend off: using the in-browser data (results kept in this browser only).'
      : reset === null ? 'Could not reset the music data (old backend?). Restart it: python -m backend.app' : 'Music data reset.')
    begin()
    useTheme.getState().setTheme(DEFAULT_THEME)
    signInLocally(navigate, EXPERIMENT_USER, 'Participant')
  }
  const download = () => {
    const a = document.createElement('a')
    a.href = URL.createObjectURL(new Blob([trialsCsv(trials)], { type: 'text/csv' }))
    a.download = 'trials.csv'
    a.click()
  }

  return (
    <div className="overflow-y-auto bg-bg text-text p-10" style={{ height: '100vh' }}>
      <h1 className="text-[30px] font-extrabold">🧪 Maestro experiment</h1>
      <p className="text-muted mt-1 max-w-[860px]">3 input methods × {TASKS.length} tasks per participant, order from a Latin square. Protocol: docs/experiment/protocol.md. Calibrate gaze first on <Link className="text-accent2 font-bold" to="/calibrate">/calibrate</Link>. <Link className="text-accent2 font-bold" to="/home">Back to the app →</Link></p>
      <div className="mt-6 flex items-center gap-3">
        <label className="font-bold">Participant number</label>
        <input type="number" min={1} max={99} value={n} onChange={e => setN(Number(e.target.value))}
          className="w-24 rounded-lg bg-panel2 border border-line px-3 py-2 text-lg font-bold" />
        <span className="text-muted">Order: <b className="text-text">{orderFor(n).map(c => CONDITIONS[c].label).join(' → ')}</b></span>
        <button onClick={() => void start(() => beginExperiment(n))} className="rounded-xl bg-ok text-[#06281b] font-extrabold px-5 py-2.5">Start P{String(n).padStart(2, '0')} →</button>
      </div>
      {paused && <p className="mt-4"><button onClick={() => void start(resumeExperiment)} className="rounded-xl bg-warn text-[#111] font-extrabold px-5 py-2.5">Continue {participant} →</button>
        <span className="text-muted ml-3">Stopped at method {conditionIndex + 1}/3 ({CONDITIONS[order[conditionIndex]].label}), {paused === 'sus' ? 'questionnaire' : `task ${taskIndex + 1}/${TASKS.length}`}.</span></p>}
      {status && <p className="mt-2 text-warn">{status}</p>}
      {phase !== 'off' && <p className="mt-2 text-muted">Running: {participant} ({phase}). On the stage: G start task · E mark error · N give up.</p>}
      <h2 className="text-[20px] font-bold mt-8">Results</h2>
      <p className={saved && !unsent.length ? 'text-ok' : 'text-warn'}>{saved ? `Saved on disk: ${saved.trials.length} trials, ${saved.sus.length} SUS.` : 'Backend off: showing this browser\'s copy.'}{unsent.length > 0 && ` ${unsent.length} not saved yet (sent again automatically).`}</p>
      <p className="text-muted">Backend CSV: <a className="text-accent2 font-bold" href={`${BACKEND_URL}/experiments/trials.csv`} target="_blank" rel="noreferrer">trials.csv</a> · <a className="text-accent2 font-bold" href={`${BACKEND_URL}/experiments/sus.csv`} target="_blank" rel="noreferrer">sus.csv</a> · This browser: {trials.length} trials, {sus.length} SUS <button className="text-accent2 font-bold ml-2" onClick={download}>download trials.csv</button></p>
      <table className="tl mt-3" style={{ width: 900 }}>
        <thead><tr><th>Participant</th><th>Method</th><th>Task</th><th>Time (s)</th><th>Errors</th><th>Undo</th><th>Success</th></tr></thead>
        <tbody>{(saved?.trials ?? trialsCsv(trials).split('\n').slice(1).map(l => l.split(','))).map((t, i) => (
          <tr key={i}><td>{t[0]}</td><td>{t[1]}</td><td>{t[3]}</td><td>{Number(t[6]).toFixed(1)}</td><td>{t[7]}</td><td>{t[8]}</td><td>{t[9] === '1' ? '✔' : '✗'}</td></tr>
        ))}</tbody>
      </table>
    </div>
  )
}
