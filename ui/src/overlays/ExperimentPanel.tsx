/**
 * The experiment, on the stage (docs/experiment/protocol.md): the current condition and task
 * for the participant to read, a timer, and the SUS questionnaire after each condition.
 * Shown only while an experiment session runs (started from /experiment).
 */
import { useEffect, useState } from 'react'
import { CONDITIONS, TASKS, TASK_LIMIT_MS } from '../config/experiment'
import { conditionLabel, currentCondition, submitSus, useExperiment } from '../store/experiment'

const SUS_ITEMS = [
  'I think that I would like to use this system frequently.',
  'I found the system unnecessarily complex.',
  'I thought the system was easy to use.',
  'I think that I would need the support of a technical person to be able to use this system.',
  'I found the various functions in this system were well integrated.',
  'I thought there was too much inconsistency in this system.',
  'I would imagine that most people would learn to use this system very quickly.',
  'I found the system very cumbersome to use.',
  'I felt very confident using the system.',
  'I needed to learn a lot of things before I could get going with this system.',
]

function Sus() {
  const [answers, setAnswers] = useState<number[]>(Array(10).fill(0))
  const done = answers.every(a => a > 0)
  return (
    <div className="modal" style={{ left: 250, top: 40, width: 940, padding: 24, zIndex: 50 }}>
      <div style={{ fontSize: 12, color: 'var(--accent2)', fontWeight: 800, letterSpacing: 1.2 }}>QUESTIONNAIRE · {conditionLabel(currentCondition()).toUpperCase()}</div>
      <div className="sub">1 = strongly disagree · 5 = strongly agree (the experimenter clicks the answers)</div>
      <div style={{ marginTop: 10 }}>
        {SUS_ITEMS.map((q, i) => (
          <div key={i} style={{ display: 'flex', alignItems: 'center', gap: 10, padding: '6px 0', borderBottom: '1px solid var(--line)' }}>
            <div style={{ flex: 1, fontSize: 14.5 }}>{i + 1}. {q}</div>
            {[1, 2, 3, 4, 5].map(v => (
              <button key={v} onClick={() => setAnswers(a => a.map((x, j) => (j === i ? v : x)))}
                style={{ width: 38, height: 34, borderRadius: 8, fontWeight: 800, border: '1px solid var(--line)',
                  background: answers[i] === v ? 'var(--accent)' : 'var(--panel2)', color: answers[i] === v ? '#fff' : 'var(--text)' }}>{v}</button>
            ))}
          </div>
        ))}
      </div>
      <button disabled={!done} onClick={() => submitSus(answers)}
        style={{ marginTop: 14, height: 48, padding: '0 24px', borderRadius: 12, fontWeight: 800, background: done ? 'var(--ok)' : 'var(--panel2)', color: done ? '#06281b' : 'var(--dim)' }}>
        Save answers →
      </button>
    </div>
  )
}

export function ExperimentPanel() {
  const { phase, participant, order, conditionIndex, taskIndex, startedAt, errors, undos } = useExperiment()
  const [, tick] = useState(0)
  useEffect(() => {
    const t = setInterval(() => tick(n => n + 1), 250)
    return () => clearInterval(t)
  }, [])
  if (phase === 'off') return null
  const condition = order[conditionIndex]
  const task = TASKS[taskIndex]
  const elapsed = phase === 'running' ? (Date.now() - startedAt) / 1000 : 0
  return (
    <>
      <div style={{ position: 'absolute', left: 254, top: 8, zIndex: 48, display: 'flex', gap: 12, alignItems: 'center', background: 'var(--panel)',
        border: '2px solid var(--warn)', borderRadius: 14, padding: '8px 14px', maxWidth: 900, boxShadow: '0 10px 30px rgba(0,0,0,.4)' }}>
        <span className="pill" style={{ background: 'var(--warn)', color: '#111' }}>EXPERIMENT {participant}</span>
        {phase === 'done' ? <b>All conditions done. Thank you! 🎉</b> : <>
          <span style={{ fontSize: 13, color: 'var(--muted)' }}>Method {conditionIndex + 1}/3: <b style={{ color: 'var(--text)' }}>{CONDITIONS[condition].label}</b></span>
          {phase !== 'sus' && <span style={{ fontSize: 15 }}>Task {taskIndex + 1}/4: <b>{task.prompt}</b></span>}
          {phase === 'ready' && <span className="pill">Experimenter: press G to start</span>}
          {phase === 'running' && <span className="pill" style={{ fontVariantNumeric: 'tabular-nums' }}>⏱ {elapsed.toFixed(1)} s / {TASK_LIMIT_MS / 1000} · errors {errors} · undo {undos} · E error · N give up</span>}
        </>}
      </div>
      {phase === 'ready' && taskIndex === 0 && (
        <div style={{ position: 'absolute', left: 254, top: 64, zIndex: 48, background: 'var(--panel)', border: '1px solid var(--line)', borderRadius: 12, padding: '8px 14px', fontSize: 14, color: 'var(--muted)' }}>
          {CONDITIONS[condition].how}
        </div>
      )}
      {phase === 'sus' && <Sus />}
    </>
  )
}
