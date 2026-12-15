/**
 * Where the user is looking (R14), as a soft dot on the stage, plus a "Calibrate gaze" chip
 * when no gaze is coming in. The dot hides 1 s after the last gaze point.
 */
import { useEffect, useState } from 'react'
import { useGaze } from '../store/gaze'
import { clearGazed } from '../store/focus'

export function GazeDot() {
  const last = useGaze(s => s.last)
  const [, tick] = useState(0)
  useEffect(() => {
    const t = setInterval(() => tick(n => n + 1), 500)
    return () => clearInterval(t)
  }, [])
  const fresh = !!last && Date.now() - last.at < 1000
  useEffect(() => { if (!fresh) clearGazed() }, [fresh])
  if (!fresh || !last) return null
  return <div className="gaze-dot" style={{ left: last.x, top: last.y }} aria-hidden />
}
