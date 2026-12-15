/**
 * Set up: what a person does once on a computer, done here instead of in a terminal.
 *   Your face  - pick a profile and look at the camera. The gesture process takes the
 *                photos (vision/face/identify.py, `enrollment` messages, like /calibrate)
 *                and from then on signs that person in by face (R10).
 *   More       - gaze calibration, the gaze heatmap and the experiment page.
 * Reached from the sidebar; every tile is on the highlight, so gestures work here too.
 */
import { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { E } from '../components/Art'
import { useFocusable } from '../components/useFocusable'
import { useGestureEmoji } from '../components/useGestureEmoji'
import { signInLocally } from '../input/controller'
import { inputBus } from '../input/inputBus'
import { makeMessage, type EnrollmentMsg } from '../input/messages'
import { sendToServer } from '../input/wsAdapter'
import { useAsync } from '../lib/useAsync'
import * as api from '../services/api'
import { useConnection } from '../store/connection'
import { useSession } from '../store/session'
import { useUi } from '../store/ui'
import type { User } from '../types'

const NO_ANSWER_MS = 3000
const send = (data: EnrollmentMsg['data']) => sendToServer(makeMessage('enrollment', 'ui', data))

interface Progress { userId: string; taken: number; count: number }

function FaceTile({ user, enrolled, progress, autoFocus, onStart, onRemove }: {
  user: User; enrolled: boolean; progress: Progress | null; autoFocus: boolean; onStart: () => void; onRemove: () => void
}) {
  const tile = useFocusable(`setup-face-${user.id}`, { onSelect: onStart, autoFocus })
  const remove = useFocusable<HTMLSpanElement>(`setup-face-remove-${user.id}`, { onSelect: onRemove })
  const mine = progress?.userId === user.id ? progress : null
  return (
    <div style={{ textAlign: 'center' }}>
      <div ref={tile.ref} {...tile.props} className={`card ${tile.focused ? 'target' : ''}`} style={{ padding: '18px 10px' }}>
        <div className="av" style={{ width: 72, height: 72, fontSize: 30, background: user.color, margin: '0 auto' }}>{user.name[0]}</div>
        <div className="t" style={{ marginTop: 12 }}>{user.name}</div>
        <div className="a" style={{ color: mine ? 'var(--warn)' : enrolled ? 'var(--ok)' : undefined }}>
          {mine ? `Look at the camera · ${mine.taken} / ${mine.count}` : enrolled ? '✔ Face added' : 'Add my face'}
        </div>
      </div>
      {enrolled && !mine && (
        <span ref={remove.ref} {...remove.props} className={`pill ${remove.focused ? 'target' : ''}`} style={{ marginTop: 10 }}>Remove face</span>
      )}
    </div>
  )
}

function LinkTile({ id, icon, title, text, to }: { id: string; icon: string; title: string; text: string; to: string }) {
  const navigate = useNavigate()
  const { ref, focused, props } = useFocusable(`setup-${id}`, { onSelect: () => navigate(to) })
  return (
    <div ref={ref} {...props} className={`card ${focused ? 'target' : ''}`} style={{ display: 'flex', alignItems: 'center', gap: 14 }}>
      <E style={{ fontSize: 34 }}>{icon}</E>
      <div><div className="t" style={{ marginTop: 0 }}>{title}</div><div className="a">{text}</div></div>
    </div>
  )
}

export function Setup() {
  const navigate = useNavigate()
  const g = useGestureEmoji()
  const server = useConnection(s => s.server)
  const { data: users } = useAsync(() => api.getUsers(), [])
  /** Who has a face enrolled; null until the camera process answers. */
  const [enrolled, setEnrolled] = useState<string[] | null>(null)
  const [progress, setProgress] = useState<Progress | null>(null)
  const [noAnswer, setNoAnswer] = useState(false)
  const [note, setNote] = useState<string | null>(null)
  const latest = useRef({ users, progress })
  latest.current = { users, progress }

  useEffect(() => inputBus.subscribe('enrollment', ({ data }) => {
    if (data.enrolled) { setEnrolled(data.enrolled); setNoAnswer(false) }
    if (data.phase === 'progress' && data.user_id) setProgress({ userId: data.user_id, taken: data.taken ?? 0, count: data.count ?? 5 })
    if (data.phase !== 'result') return
    setProgress(null)
    if (!data.ok || !data.user_id) return setNote('No face was seen. Sit facing the camera, then try again.')
    const name = latest.current.users?.find(u => u.id === data.user_id)?.name ?? data.user_id
    if (useSession.getState().activeUserId === data.user_id) useUi.getState().showToast({ emoji: '🙂', text: `Face added: ${name}` })
    else signInLocally(navigate, data.user_id, name)
  }), [navigate])

  // Ask who is enrolled, again whenever the server comes back.
  useEffect(() => {
    send({ phase: 'status' })
    const t = setTimeout(() => setNoAnswer(true), NO_ANSWER_MS)
    return () => clearTimeout(t)
  }, [server])

  // Leaving in the middle of an enrollment cancels it.
  useEffect(() => () => { if (latest.current.progress) send({ phase: 'cancel' }) }, [])

  const start = (userId: string) => {
    if (progress) return
    setNote(send({ phase: 'start', user_id: userId }) ? null : 'The camera is not connected. Start Maestro with the desktop icon, then try again.')
  }
  const cameraOff = enrolled === null && noAnswer

  return (
    <>
      <h1>Set up</h1>
      <div className="sub">Add your face and calibrate your eyes here. {g('yes')} to choose · {g('back')} to go back</div>

      <h2>Your face</h2>
      <div className="sub" style={{ width: 860 }}>
        Choose your profile and look at the camera. Maestro takes 5 photos, then signs you in whenever it sees you. Face data stays on this computer.
      </div>
      {(note || cameraOff) && (
        <div style={{ color: 'var(--warn)', fontWeight: 700, fontSize: 14.5, marginTop: 10, width: 860 }}>
          {note ?? 'The camera is not answering. Start Maestro with the desktop icon so the camera can see you.'}
        </div>
      )}
      <div className="grid" style={{ gridTemplateColumns: 'repeat(5,1fr)', marginTop: 14, width: 860 }}>
        {(users ?? []).map((u, i) => (
          <FaceTile key={u.id} user={u} enrolled={!!enrolled?.includes(u.id)} progress={progress} autoFocus={i === 0}
            onStart={() => start(u.id)} onRemove={() => send({ phase: 'remove', user_id: u.id })} />
        ))}
      </div>

      <h2>More</h2>
      <div className="grid" style={{ gridTemplateColumns: 'repeat(3,1fr)', width: 860, paddingBottom: 24 }}>
        <LinkTile id="calibrate" icon="👀" title="Calibrate gaze" text="9 dots, about 15 seconds" to="/calibrate" />
        <LinkTile id="heatmap" icon="🔥" title="Gaze heatmap" text="Where people looked" to="/heatmap" />
        <LinkTile id="experiment" icon="🧪" title="Experiment" text="Run a study session" to="/experiment" />
      </div>
    </>
  )
}
