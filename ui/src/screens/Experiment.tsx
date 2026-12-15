/**
 * /experiment: set up a participant's session (docs/experiment/protocol.md). Enter the
 * participant number; the condition order comes from the Latin square. "Start" resets the
 * music data on the backend, signs in the experiment profile and opens Home with the
 * experiment panel. Results: the backend's CSV, or this browser's copy when it is off.
 */
import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { CONDITIONS, EXPERIMENT_USER, TASKS, orderFor } from '../config/experiment'
import { DEFAULT_THEME } from '../config/themes'
import { signInLocally } from '../input/controller'
import { BACKEND_URL, remote } from '../services/http'
import { beginExperiment, trialsCsv, useExperiment } from '../store/experiment'
import { useTheme } from '../store/theme'

export function Experiment() {
  const navigate = useNavigate()
  const { trials, sus, phase, participant } = useExperiment()
  const [n, setN] = useState(1)
  const [status, setStatus] = useState('')

  const start = async () => {
    const reset = await remote('POST', '/admin/reset').catch(() => null)
    setStatus(reset === undefined ? 'Backend off: using the in-browser data (results kept in this browser only).'
      : reset === null ? 'Could not reset the music data (old backend?). Restart it: python -m backend.app' : 'Music data reset.')
    beginExperiment(n)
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
        <button onClick={() => void start()} className="rounded-xl bg-ok text-[#06281b] font-extrabold px-5 py-2.5">Start P{String(n).padStart(2, '0')} →</button>
      </div>
      {status && <p className="mt-2 text-warn">{status}</p>}
      {phase !== 'off' && <p className="mt-2 text-muted">Running: {participant} ({phase}). On the stage: G start task · E mark error · N give up.</p>}
      <h2 className="text-[20px] font-bold mt-8">Results</h2>
      <p className="text-muted">Backend CSV: <a className="text-accent2 font-bold" href={`${BACKEND_URL}/experiments/trials.csv`} target="_blank" rel="noreferrer">trials.csv</a> · <a className="text-accent2 font-bold" href={`${BACKEND_URL}/experiments/sus.csv`} target="_blank" rel="noreferrer">sus.csv</a> · This browser: {trials.length} trials, {sus.length} SUS <button className="text-accent2 font-bold ml-2" onClick={download}>download trials.csv</button></p>
      <table className="tl mt-3" style={{ width: 900 }}>
        <thead><tr><th>Participant</th><th>Method</th><th>Task</th><th>Time (s)</th><th>Errors</th><th>Undo</th><th>Success</th></tr></thead>
        <tbody>{trials.map((t, i) => (
          <tr key={i}><td>{t.participant}</td><td>{t.condition}</td><td>{t.task}</td><td>{(t.end_ts - t.start_ts).toFixed(1)}</td><td>{t.errors}</td><td>{t.undo_count}</td><td>{t.success ? '✔' : '✗'}</td></tr>
        ))}</tbody>
      </table>
    </div>
  )
}
