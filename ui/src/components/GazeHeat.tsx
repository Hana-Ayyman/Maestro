/**
 * Live gaze heat (Phase IV rubric item *Gaze Tracking Heatmap*): a heat layer over the app
 * itself. Where the user looks gets warmer the longer they look (blue → green → yellow →
 * red, full red after about 3 s on one spot) and cools again, because only the last 30 s on
 * the current screen are drawn. Turned on with "Live heat" in the sidebar; never drawn
 * during an experiment, so it cannot affect the results. /heatmap is the full report.
 */
import { useEffect, useRef } from 'react'
import { renderHeatmap, type Point } from '../lib/heatmap'
import { useExperiment } from '../store/experiment'
import { useGaze } from '../store/gaze'
import { useSession } from '../store/session'

const WINDOW_S = 30
const FULL_SCALE = 45      // samples on one spot for full red: about 3 s at 15 Hz
const REDRAW_MS = 250

export function GazeHeat() {
  const on = useGaze(s => s.heat)
  const inExperiment = useExperiment(s => s.phase !== 'off')
  const canvas = useRef<HTMLCanvasElement>(null)
  const show = on && !inExperiment

  useEffect(() => {
    if (!show) return
    const draw = () => {
      if (!canvas.current) return
      // Read, not subscribed: gaze points arrive at 15 Hz and must not re-render the app.
      const { samples } = useGaze.getState()
      const screen = useSession.getState().currentScreen ?? 'none'
      const since = Date.now() / 1000 - WINDOW_S
      const points: Point[] = []
      for (let i = samples.length - 1; i >= 0 && samples[i].ts >= since; i--) {
        if (samples[i].screen === screen) points.push(samples[i])
      }
      renderHeatmap(canvas.current, points, 40, FULL_SCALE)
    }
    draw()
    const timer = setInterval(draw, REDRAW_MS)
    return () => clearInterval(timer)
  }, [show])

  if (!show) return null
  return <canvas ref={canvas} className="gaze-heat" width={1440} height={900} aria-hidden />
}
