/**
 * /calibrate: 9-point gaze calibration (R14). The user looks at each dot for 1.5 s while
 * the gesture process records eye features (vision/gaze/stage.py); then it fits the
 * mapping and replies with its mean error. Rendered on the 1440 x 900 stage so the dot
 * positions are exactly the stage pixels the gaze points will use.
 */
import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { makeMessage } from '../input/messages'
import { sendToServer } from '../input/wsAdapter'
import { useConnection } from '../store/connection'
import { useGaze } from '../store/gaze'
import { useSession } from '../store/session'

/** Same 9 points as vision/gaze/calibration.py: 10 %, 50 %, 90 % of the stage. */
export const CALIBRATION_POINTS = [0.1, 0.5, 0.9].flatMap(fy => [0.1, 0.5, 0.9].map(fx => ({ x: Math.round(1440 * fx), y: Math.round(900 * fy) })))
const DOT_MS = 1500

type Phase = 'intro' | 'running' | 'waiting' | 'done'

export function Calibrate() {
  const navigate = useNavigate()
  const server = useConnection(s => s.server)
  const error = useGaze(s => s.calibrationError)
  const [phase, setPhase] = useState<Phase>('intro')
  const [index, setIndex] = useState(0)
  const send = (data: Parameters<typeof makeMessage<'calibration'>>[2]) => sendToServer(makeMessage('calibration', 'ui', data))

  useEffect(() => {
    if (phase !== 'intro') return
    const t = setTimeout(() => {
      useGaze.getState().set({ calibrationError: null })
      send({ phase: 'start', user_id: useSession.getState().activeUserId })
      setPhase('running')
    }, 3000)
    return () => clearTimeout(t)
  }, [phase])

  useEffect(() => {
    if (phase !== 'running') return
    if (index >= CALIBRATION_POINTS.length) {
      send({ phase: 'done' })
      setPhase('waiting')
      return
    }
    send({ phase: 'point', ...CALIBRATION_POINTS[index] })
    const t = setTimeout(() => setIndex(i => i + 1), DOT_MS)
    return () => clearTimeout(t)
  }, [phase, index])

  useEffect(() => {
    if (phase === 'waiting' && error !== null) setPhase('done')
    if (phase !== 'waiting') return
    const t = setTimeout(() => setPhase('done'), 5000)
    return () => clearTimeout(t)
  }, [phase, error])

  useEffect(() => {
    if (phase !== 'done') return
    const t = setTimeout(() => navigate(-1), 4000)
    return () => clearTimeout(t)
  }, [phase, navigate])

  const p = CALIBRATION_POINTS[Math.min(index, CALIBRATION_POINTS.length - 1)]
  return (
    <div className="screen on" style={{ background: '#0E0F14' }}>
      {phase === 'running' && (
        <div style={{ position: 'absolute', left: p.x - 22, top: p.y - 22, width: 44, height: 44, borderRadius: '50%', background: '#7C5CFF',
          boxShadow: '0 0 0 10px rgba(124,92,255,.25), 0 0 40px rgba(124,92,255,.8)', display: 'grid', placeItems: 'center' }}>
          <div style={{ width: 10, height: 10, borderRadius: '50%', background: '#fff' }} />
        </div>
      )}
      <div style={{ position: 'absolute', left: 0, right: 0, top: 380, textAlign: 'center', pointerEvents: 'none' }}>
        {phase === 'intro' && <>
          <div style={{ fontSize: 40, fontWeight: 850 }}>👀 Gaze calibration</div>
          <div className="sub" style={{ fontSize: 20, marginTop: 12 }}>Keep your head still and look at each purple dot until it moves. 9 dots, about 15 seconds.</div>
          {!server && <div style={{ color: 'var(--warn)', fontSize: 17, marginTop: 18, fontWeight: 700 }}>The gesture module is not connected: start it so the camera can record your eyes.</div>}
        </>}
        {phase === 'running' && <div className="sub" style={{ fontSize: 18, marginTop: 220 }}>Dot {index + 1} of 9</div>}
        {phase === 'waiting' && <div style={{ fontSize: 28, fontWeight: 800 }}>Fitting…</div>}
        {phase === 'done' && (error !== null
          ? <><div style={{ fontSize: 34, fontWeight: 850, color: 'var(--ok)' }}>✔ Calibrated</div><div className="sub" style={{ fontSize: 20, marginTop: 10 }}>Average error {Math.round(error)} px {error > 80 ? '· consider calibrating again' : ''}</div></>
          : <><div style={{ fontSize: 34, fontWeight: 850, color: 'var(--warn)' }}>No answer from the camera</div><div className="sub" style={{ fontSize: 20, marginTop: 10 }}>Is the gesture module running with gaze on?</div></>)}
      </div>
    </div>
  )
}
