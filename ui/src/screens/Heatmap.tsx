/**
 * /heatmap: where people looked (Phase IV rubric item *Gaze Tracking Heatmap*).
 *
 * Gaze samples come from the backend (GET /gaze/samples) or, without it, from this browser
 * session. Filter by user, screen and experiment condition; the heatmap is drawn over a live
 * render of that screen (the gallery's demo state), at the 1440 x 900 stage scale, so hot
 * spots sit exactly on the tiles and buttons that were looked at. "Export PNG" saves the
 * heat layer for the report.
 */
import { useEffect, useMemo, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { renderHeatmap } from '../lib/heatmap'
import { remote } from '../services/http'
import { useGaze, type GazeSample } from '../store/gaze'

const SCREENS: [string, string, string][] = [
  ['home', 'Home', '2a'], ['now_playing', 'Now Playing', '3a'], ['playlist', 'Playlist', '6a'], ['search', 'Search', '4a'],
  ['library', 'Library', '5'], ['users', "Who's listening?", '1a'], ['add_to_playlist', 'Add to playlist', '7a'], ['help', 'Help', '8a'],
]
const CONDITIONS = ['', 'hand', 'maestro', 'gaze']
const W = 1080
const SCALE = W / 1440

export function Heatmap() {
  const local = useGaze(s => s.samples)
  const [remoteSamples, setRemote] = useState<GazeSample[] | null>(null)
  const [screen, setScreen] = useState('home')
  const [user, setUser] = useState('all')
  const [condition, setCondition] = useState('all')
  const [radius, setRadius] = useState(40)
  const canvas = useRef<HTMLCanvasElement>(null)

  useEffect(() => {
    void remote<GazeSample[]>('GET', '/gaze/samples').then(r => setRemote(r ?? null))
  }, [])
  const all = remoteSamples ?? local
  const users = useMemo(() => ['all', ...new Set(all.map(s => s.user))], [all])
  const shown = all.filter(s => s.screen === screen && (user === 'all' || s.user === user) && (condition === 'all' || s.condition === condition))

  useEffect(() => {
    if (canvas.current) renderHeatmap(canvas.current, shown, radius)
  }, [shown, radius])

  const exportPng = () => {
    const a = document.createElement('a')
    a.href = canvas.current!.toDataURL('image/png')
    a.download = `heatmap_${screen}_${user}_${condition}.png`
    a.click()
  }
  const demo = SCREENS.find(s => s[0] === screen)?.[2] ?? '2a'
  const chip = (on: boolean) => `rounded-lg px-3 py-1.5 text-sm font-bold border ${on ? 'border-accent bg-panel2 text-text' : 'border-line text-muted'}`

  return (
    <div className="overflow-y-auto bg-bg text-text p-8" style={{ height: '100vh' }}>
      <div className="flex items-baseline gap-4">
        <h1 className="text-[30px] font-extrabold tracking-tight">👀 Gaze heatmap</h1>
        <Link to="/home" className="text-accent2 font-bold">Back to the app →</Link>
        <Link to="/calibrate" className="text-accent2 font-bold">Calibrate gaze →</Link>
      </div>
      <p className="text-muted mt-1">{all.length} samples in total ({remoteSamples ? 'from the backend' : 'this browser session'}), <b className="text-text">{shown.length}</b> shown.</p>
      <div className="flex flex-wrap gap-2 mt-4">{SCREENS.map(([id, label]) => <button key={id} className={chip(screen === id)} onClick={() => setScreen(id)}>{label}</button>)}</div>
      <div className="flex flex-wrap gap-2 mt-2">
        {users.map(u => <button key={u} className={chip(user === u)} onClick={() => setUser(u)}>{u === 'all' ? 'All users' : u}</button>)}
        <span className="w-4" />
        {['all', ...CONDITIONS].map(c => <button key={c || 'none'} className={chip(condition === c)} onClick={() => setCondition(c)}>{c === 'all' ? 'All conditions' : c || 'no experiment'}</button>)}
        <span className="w-4" />
        <label className="text-muted text-sm flex items-center gap-2">radius <input type="range" min={20} max={90} value={radius} onChange={e => setRadius(Number(e.target.value))} /></label>
        <button className={chip(false)} onClick={exportPng}>⬇ Export PNG</button>
      </div>
      <div className="relative mt-4 rounded-xl overflow-hidden border border-line" style={{ width: W, height: 900 * SCALE }}>
        <iframe key={demo} src={`/?demo=${demo}&bridge=off&backend=off`} title="screen" tabIndex={-1}
          style={{ width: 1440, height: 900, border: 0, transform: `scale(${SCALE})`, transformOrigin: '0 0', pointerEvents: 'none', opacity: 0.85 }} />
        <canvas ref={canvas} width={1440} height={900} style={{ position: 'absolute', inset: 0, width: W, height: 900 * SCALE, pointerEvents: 'none' }} />
        {!shown.length && <div className="absolute inset-0 grid place-items-center text-muted text-lg font-bold">No gaze samples for this screen yet.</div>}
      </div>
    </div>
  )
}
