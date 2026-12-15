/**
 * DEV TOOL, not part of the product, and left out of production builds (import.meta.env.DEV).
 * Fires every message the Python modules send, so every screen and state can be tested
 * with no camera, Bluetooth or server.
 *
 * Keys (current mode's gesture): arrows = move/skip/volume · Enter = 👍/✓ · Space = ✋/⭕ ·
 * Backspace or Esc = ✊/Z · Delete = 👎 · M = 🤟 mode switch · P = presence · 1–5 = phones U1–U5.
 */
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { GESTURES, HAND_GESTURES, MAESTRO_GESTURES, MODES, gesturesFor, type GestureName, type Intent } from '../config/gestures'
import { inputBus, type Origin } from '../input/inputBus'
import type { MaestroMessage } from '../input/messages'
import { mockInput } from '../input/mockAdapter'
import { BRIDGE_URL } from '../input/wsAdapter'
import { useConnection } from '../store/connection'
import { setHourOverride, timeOfDay } from '../config/context'
import { EMOTION_EMOJI, type Emotion } from '../config/themes'
import { useSession } from '../store/session'

export const SIM_WIDTH = 340
const PHONES: [string, string, number][] = [['U1', 'Adel', -70], ['U2', 'Hana', -61], ['U3', 'Mazen', -66], ['U4', 'Marwan', -72], ['U5', 'Ahmed', -75]]
const EMOTIONS: Emotion[] = ['neutral', 'happy', 'sad', 'angry', 'surprise', 'disgust']
const OBJECTS: [string, number, string][] = [['cup', 4, '☕'], ['bottle', 2, '🥤'], ['cell phone', 9, '📱']]
const HOURS: [string, number][] = [['Morning 08:00', 8], ['Afternoon 14:00', 14], ['Evening 20:00', 20], ['Night 01:00', 1], ['Real clock', -1]]
/** Stage-pixel centre of an element (gaze points are in stage pixels). */
function stageCenter(el: Element) {
  const stage = document.getElementById('stage-root')!.getBoundingClientRect()
  const r = el.getBoundingClientRect()
  const k = 1440 / stage.width
  return { x: (r.left + r.width / 2 - stage.left) * k, y: (r.top + r.height / 2 - stage.top) * k }
}

/** Simulated gaze: 15 points a second around a target, with webcam-like jitter. */
function lookAt(targets: { x: number; y: number }[], ms: number) {
  const start = Date.now()
  const timer = setInterval(() => {
    const t = Date.now() - start
    if (t > ms) return clearInterval(timer)
    const p = targets[Math.min(targets.length - 1, Math.floor((t / ms) * targets.length))]
    mockInput.gaze(Math.round(p.x + (Math.random() - 0.5) * 50), Math.round(p.y + (Math.random() - 0.5) * 40))
  }, 66)
}

const KEYS: Record<string, Intent> = {
  ArrowRight: 'right', ArrowLeft: 'left', ArrowUp: 'up', ArrowDown: 'down',
  Enter: 'yes', ' ': 'play_pause', Backspace: 'back', Escape: 'back', Delete: 'unlike',
}

function fireIntent(intent: Intent) {
  const g = gesturesFor(intent, useSession.getState().mode)[0]
  if (g) mockInput.gesture(g)
}

function togglePhone(id: string, rssi: number) {
  if (id in useSession.getState().nearby) mockInput.userLost(id)
  else mockInput.userDiscovered(id, rssi)
}

const summary = (m: MaestroMessage) => {
  const d = m.data as Record<string, unknown>
  switch (m.type) {
    case 'gesture_detected': return `${d.gesture} (${d.mode})`
    case 'load_content': return `${d.screen}${d.action && d.action !== 'none' ? ` · ${d.action}` : ''}${d.user_id !== undefined ? ` · ${d.user_id}` : ''}`
    case 'user_discovered': case 'user_lost': return String(d.user_id)
    default: return JSON.stringify(d)
  }
}

export function DevSimulator({ open, onToggle }: { open: boolean; onToggle: () => void }) {
  const mode = useSession(s => s.mode)
  const present = useSession(s => s.present)
  const nearby = useSession(s => s.nearby)
  const face = useSession(s => s.face)
  const objects = useSession(s => s.objects)
  const [hour, setHour] = useState(-1)
  const { bridge, server, contextLive } = useConnection()
  const [feed, setFeed] = useState<{ id: number; origin: Origin; m: MaestroMessage }[]>([])

  useEffect(() => {
    let n = 0
    return inputBus.subscribeAll((m, origin) => setFeed(f => [{ id: n++, origin, m }, ...f].slice(0, 12)))
  }, [])

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.ctrlKey || e.metaKey || e.altKey) return
      if (KEYS[e.key]) { e.preventDefault(); fireIntent(KEYS[e.key]) }
      else if (e.key === 'm' || e.key === 'M') mockInput.switchMode()
      else if (e.key === 'p' || e.key === 'P') mockInput.presence(!useSession.getState().present)
      else if (/^[1-5]$/.test(e.key)) {
        const [id, , rssi] = PHONES[Number(e.key) - 1]
        togglePhone(id, rssi)
      }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [])

  const btn = 'rounded-lg bg-panel2 border border-line px-2 py-1.5 text-[12px] font-semibold hover:border-accent text-left'
  const GestureButton = ({ g }: { g: GestureName }) => (
    <button className={btn} onClick={() => mockInput.gesture(g)} title={GESTURES[g].how}>
      <span className="emoji">{GESTURES[g].emoji}</span> {g}
    </button>
  )

  if (!open) {
    return <button onClick={onToggle} className="fixed right-3 bottom-3 z-50 rounded-full bg-warn text-black font-extrabold text-xs px-3 py-2 shadow-lg">DEV ◀</button>
  }
  return (
    <aside className="fixed right-0 top-0 bottom-0 z-50 overflow-y-auto bg-[#101118] border-l border-line text-text p-3 space-y-3" style={{ width: SIM_WIDTH }}>
      <div className="flex items-center gap-2">
        <span className="rounded bg-warn text-black text-[11px] font-extrabold px-2 py-0.5">DEV TOOL</span>
        <b className="text-sm">Input simulator</b>
        <button onClick={onToggle} className="ml-auto text-muted text-xs">hide ▶</button>
      </div>
      <p className="text-[11px] text-muted leading-snug">Not part of the product. Sends the same messages as the gesture and Bluetooth modules. Keys: arrows, Enter, Space, Backspace, Delete, M, P, 1–5.</p>

      <section className="text-[11.5px] space-y-0.5">
        <div>Bridge <b>{bridge}</b> · {BRIDGE_URL}</div>
        <div>Server <b className={server ? 'text-ok' : 'text-muted'}>{server ? 'connected' : 'not connected'}</b> · context <b className={contextLive ? 'text-ok' : 'text-warn'}>{contextLive ? 'live (server)' : 'mock (browser)'}</b></div>
      </section>

      <section>
        <div className="text-[11px] font-bold text-dim mb-1">MODE · {MODES[mode].label}</div>
        <button className={btn + ' w-full'} onClick={() => mockInput.switchMode()}><span className="emoji">🤟</span> Hold 1.5 s → {mode === 'hand' ? 'Maestro' : 'Hand'} mode (M)</button>
      </section>

      <section>
        <div className="text-[11px] font-bold text-dim mb-1">HAND MODE POSES</div>
        <div className="grid grid-cols-2 gap-1">{HAND_GESTURES.map(g => <GestureButton key={g} g={g} />)}</div>
      </section>
      <section>
        <div className="text-[11px] font-bold text-dim mb-1">MAESTRO MODE ($1 recognizer)</div>
        <div className="grid grid-cols-2 gap-1">{MAESTRO_GESTURES.map(g => <GestureButton key={g} g={g} />)}</div>
      </section>

      <section>
        <div className="text-[11px] font-bold text-dim mb-1">CAMERA PRESENCE</div>
        <button className={btn + ' w-full'} onClick={() => mockInput.presence(!present)}>{present ? '🚶 Walk away (presence false)' : '👋 Come back (presence true)'} (P)</button>
      </section>

      <section>
        <div className="text-[11px] font-bold text-dim mb-1">BLUETOOTH PHONES</div>
        <div className="grid grid-cols-1 gap-1">
          {PHONES.map(([id, name, rssi], i) => (
            <button key={id} className={btn} onClick={() => togglePhone(id, rssi)}>
              {id in nearby ? '📶' : '⚪'} {i + 1} · {name} ({id}) {id in nearby ? `· ${rssi} dBm · tap to leave` : '· tap to arrive'}
            </button>
          ))}
        </div>
      </section>

      <section>
        <div className="text-[11px] font-bold text-dim mb-1">FACE (Phase IV · face ID, gender / age for guests)</div>
        <div className="grid grid-cols-2 gap-1">
          {PHONES.map(([id, name]) => (
            <button key={id} className={btn} onClick={() => mockInput.face(id)}>{face?.userId === id ? '🙂' : '⚪'} {name}'s face</button>
          ))}
          <button className={btn} onClick={() => mockInput.face('unknown', 'female', 'adult')}>👩 Unknown woman</button>
          <button className={btn} onClick={() => mockInput.face('unknown', 'male', 'adult')}>👨 Unknown man</button>
          <button className={btn} onClick={() => mockInput.face('unknown', 'male', 'senior')}>👴 Unknown, 60+</button>
          <button className={btn} onClick={() => face && mockInput.faceLost(face.userId)}>🚫 Face leaves</button>
        </div>
      </section>

      <section>
        <div className="text-[11px] font-bold text-dim mb-1">EXPRESSION (Phase IV)</div>
        <div className="grid grid-cols-3 gap-1">
          {EMOTIONS.map(e => <button key={e} className={btn} onClick={() => mockInput.emotion(e)}><span className="emoji">{EMOTION_EMOJI[e]}</span> {e}</button>)}
        </div>
      </section>

      <section>
        <div className="text-[11px] font-bold text-dim mb-1">OBJECTS (YOLO) · $1 WITH AN OBJECT</div>
        <div className="grid grid-cols-1 gap-1">
          {OBJECTS.map(([label, id, emoji]) => (
            <button key={label} className={btn} onClick={() => mockInput.object(label, id, !(id in objects))}>
              {id in objects ? '✅' : '⚪'} <span className="emoji">{emoji}</span> {label} #{id} {id in objects ? '· tap to remove' : '· tap to show'}
            </button>
          ))}
          <div className="grid grid-cols-2 gap-1">
            <button className={btn} onClick={() => mockInput.objectGesture('bottle', 2, 'circle')}>🥤 ⭕ circle</button>
            <button className={btn} onClick={() => mockInput.objectGesture('bottle', 2, 'swipe_right')}>🥤 ➡️ swipe</button>
          </div>
        </div>
      </section>

      <section>
        <div className="text-[11px] font-bold text-dim mb-1">GAZE (Phase IV · R14)</div>
        <div className="grid grid-cols-1 gap-1">
          <button className={btn} onClick={() => {
            const tiles = document.querySelectorAll('[data-focus-id^="home-pick-"]')
            if (tiles[3]) lookAt([stageCenter(tiles[3])], 1600)
          }}>👀 Look at the 4th quick pick (1.6 s → highlight moves)</button>
          <button className={btn} onClick={() => {
            const els = [...document.querySelectorAll('#stage-root [data-focus-id]')].slice(0, 14)
            lookAt(els.map(stageCenter).sort(() => Math.random() - 0.5), 6000)
          }}>👀 Scan the screen (6 s, for the heatmap)</button>
          <div className="grid grid-cols-2 gap-1">
            <Link to="/calibrate" className={btn}>🎯 Calibrate</Link>
            <Link to="/heatmap" className={btn}>🔥 Heatmap</Link>
          </div>
        </div>
      </section>

      <section>
        <div className="text-[11px] font-bold text-dim mb-1">TIME OF DAY · {timeOfDay().tod}</div>
        <div className="grid grid-cols-2 gap-1">
          {HOURS.map(([label, h]) => (
            <button key={label} className={btn + (hour === h ? ' border-accent' : '')} onClick={() => { setHourOverride(h < 0 ? null : h); setHour(h) }}>{label}</button>
          ))}
        </div>
      </section>

      <section>
        <div className="text-[11px] font-bold text-dim mb-1">MESSAGES (newest first)</div>
        <div className="space-y-0.5 font-mono text-[10.5px]">
          {feed.map(({ id, origin, m }) => (
            <div key={id} className="truncate"><span className={origin === 'ws' ? 'text-ok' : 'text-dim'}>{origin}</span> <b>{m.type}</b> {summary(m)}</div>
          ))}
        </div>
      </section>
      <Link to="/gallery" className="block text-accent2 text-xs font-bold">Open the screen gallery →</Link>
    </aside>
  )
}
