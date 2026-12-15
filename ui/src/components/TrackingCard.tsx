/**
 * Ported from the mockups' cam() (Phase 1 "webcam / hand-tracking indicator", top-right).
 * Phase II: the gesture module owns the webcam and streams its annotated preview (live
 * skeleton, mode, hold ring) to CAMERA_STREAM, shown here. Without the module (offline demo,
 * Dev Simulator) the card falls back to the mockups' drawn hand, posed by the last gesture.
 * Around it: the mode badge where "LIVE · 30 fps" was (Mazen asked for a badge next to the
 * webcam indicator), presence, the phone that signed the user in, and the server connection.
 */
import { useEffect, useState } from 'react'
import { TIMING } from '../config/context'
import { GESTURES, MODES, type GestureName } from '../config/gestures'
import { backendUp } from '../services/http'
import { useConnection } from '../store/connection'
import { useGaze } from '../store/gaze'
import { useSession } from '../store/session'
import { E } from './Art'
import { useRecent } from './useRecent'
import { useUser } from './useUser'

type Pose = 'open' | 'point'
// The mockups' 21-landmark hand skeleton (hand(x, y, s, pose)).
const POSES: Record<Pose, number[][]> = {
  open: [[0, 0], [-14, -8], [-24, -18], [-30, -28], [-36, -36], [-12, -34], [-14, -50], [-15, -60], [-16, -69], [-2, -36], [-2, -54], [-2, -65], [-2, -75], [8, -34], [10, -50], [11, -60], [12, -68], [17, -28], [21, -40], [23, -48], [25, -55]],
  point: [[0, 0], [-14, -8], [-20, -18], [-16, -26], [-10, -28], [-10, -34], [-12, -50], [-13, -62], [-14, -72], [-2, -32], [0, -38], [-2, -28], [-3, -24], [7, -30], [8, -35], [6, -26], [5, -22], [14, -26], [15, -31], [13, -24], [12, -20]],
}
const BONES = [[0, 1], [1, 2], [2, 3], [3, 4], [0, 5], [5, 6], [6, 7], [7, 8], [5, 9], [9, 10], [10, 11], [11, 12], [9, 13], [13, 14], [14, 15], [15, 16], [13, 17], [0, 17], [17, 18], [18, 19], [19, 20]]

function Hand({ x, y, s, pose }: { x: number; y: number; s: number; pose: Pose }) {
  const p = POSES[pose].map(([a, b]) => [x + a * s, y + b * s])
  return (
    <g>
      {BONES.map(([a, b], i) => <line key={i} x1={p[a][0]} y1={p[a][1]} x2={p[b][0]} y2={p[b][1]} stroke="#A58BFF" strokeWidth="1.6" />)}
      {p.map((q, i) => <circle key={i} cx={q[0]} cy={q[1]} r={i === 8 && pose === 'point' ? 3.2 : 1.9} fill={i === 8 && pose === 'point' ? '#3DDC97' : '#fff'} />)}
    </g>
  )
}

const poseOf = (g: GestureName | undefined): Pose => (g === 'point_up' || g === 'point_down' ? 'point' : 'open')

/** gesture_module.py's preview stream (video_stream.py). Local only. */
const CAMERA = 'http://127.0.0.1:8766'
const RETRY_MS = 3_000

/**
 * The live preview. Retries while the module is down. A stopped MJPEG stream just freezes on
 * its last frame without an error, so while live it also pings the module and drops back to
 * the drawn hand when the ping fails.
 */
function useCameraStream() {
  const [attempt, setAttempt] = useState(0)
  const [live, setLive] = useState(false)
  useEffect(() => {
    const timer = setInterval(() => {
      if (!live) return setAttempt(a => a + 1)
      fetch(`${CAMERA}/ping`, { mode: 'no-cors', cache: 'no-store' }).catch(() => setLive(false))
    }, RETRY_MS)
    return () => clearInterval(timer)
  }, [live])
  const img = (
    <img key={attempt} src={`${CAMERA}/stream?a=${attempt}`} alt="Live camera with the tracked skeleton"
      onLoad={() => setLive(true)} onError={() => setLive(false)}
      style={{ position: 'absolute', inset: 0, width: '100%', height: '100%', objectFit: 'cover', display: live ? 'block' : 'none' }} />
  )
  return { img, live }
}

export function TrackingCard() {
  const mode = useSession(s => s.mode)
  const present = useSession(s => s.present)
  const last = useSession(s => s.lastGesture)
  const userId = useSession(s => s.activeUserId)
  const nearby = useSession(s => s.nearby)
  const { bridge, server, contextLive } = useConnection()
  const gazeLast = useGaze(st => st.last)
  const calibrated = useGaze(st => st.calibrated)
  const user = useUser(userId)
  const fresh = useRecent(last?.at, TIMING.gestureFlashMs)
  const camera = useCameraStream()

  const phone = userId && userId !== 'guest' && userId in nearby ? `📶 ${user?.name ?? userId}'s phone` : '📶 No phone'
  const others = Object.keys(nearby).filter(id => id !== userId).length
  const status = present ? 'Tracking' : 'Away'
  const col = present ? 'var(--ok)' : 'var(--warn)'
  const link = bridge === 'off' ? 'Offline demo · mock context'
    : server ? (contextLive ? 'Server live · context live' : 'Server live · mock context')
    : bridge === 'open' ? 'Bridge up · server not reached' : 'No bridge · mock context'
  const linkCol = server ? 'var(--ok)' : bridge === 'open' ? 'var(--warn)' : 'var(--dim)'
  // Heuristic evaluation fixes (docs/heuristic-evaluation.md, H1): say when changes are not saved
  // and whether gaze is working, instead of leaving the user to guess.
  const saved = backendUp() ? '' : ' · changes not saved'
  const gazeLive = !!gazeLast && Date.now() - gazeLast.at < 2000

  return (
    <div className="cam">
      <div className={`feed${camera.live ? ' live' : ''}`}>
        {camera.img}
        <div className="rec" style={{ background: mode === 'maestro' ? 'rgba(var(--gesture-rgb),.85)' : 'rgba(0,0,0,.55)' }}>
          <E>{MODES[mode].emoji}</E>{MODES[mode].label.toUpperCase()}
        </div>
        {present && !camera.live && <><div className="head" /><div className="person" /></>}
        {!camera.live && <svg viewBox="0 0 220 132">{present && <Hand x={150} y={118} s={1.05} pose={poseOf(last?.name)} />}</svg>}
        {last && (
          <div key={last.at} className={fresh ? 'flash' : ''} style={{
            position: 'absolute', left: 14, bottom: 12, width: 54, height: 54, borderRadius: 14, display: 'grid', placeItems: 'center',
            background: fresh ? 'rgba(var(--gesture-rgb),.35)' : 'rgba(0,0,0,.35)', fontSize: 30, opacity: fresh ? 1 : 0.55,
          }}><E>{GESTURES[last.name].emoji}</E></div>
        )}
        {!present && <div style={{ position: 'absolute', inset: 0, display: 'grid', placeItems: 'center', color: 'var(--warn)', fontWeight: 700, fontSize: 13, background: camera.live ? 'rgba(0,0,0,.45)' : undefined }}>Nobody in view</div>}
      </div>
      <div className="stat">
        <span className="dot" style={{ background: col, boxShadow: `0 0 8px ${col}` }} />
        <b>{status}</b>&nbsp;·&nbsp;{last && fresh ? `${GESTURES[last.name].label}${last.mode === 'maestro' ? ' (Maestro)' : ''}` : present ? 'Ready for a gesture' : 'Show ✋ to resume'}
      </div>
      <div className="row2">
        <span className={`tag ${present ? 'ok' : 'warn'}`}>{present ? '👋 Present' : '⏳ Away'}</span>
        <span className={`tag ${phone === '📶 No phone' ? '' : 'ok'}`}>{phone}{others ? ` +${others}` : ''}</span>
        {last && <span className="tag ac"><E>{GESTURES[last.name].emoji}</E> {GESTURES[last.name].label}</span>}
        {server && <span className={`tag ${gazeLive ? 'ok' : ''}`}>{gazeLive ? '👀 Gaze on' : calibrated ? '👀 Gaze lost' : '👀 Calibrate gaze'}</span>}
      </div>
      <div className="stat" style={{ fontSize: 10.5, paddingTop: 4 }}>
        <span className="dot" style={{ width: 6, height: 6, background: linkCol, boxShadow: 'none' }} />{link}{saved}
      </div>
    </div>
  )
}
