/**
 * Global states drawn over every screen (gallery #14, #16, #17, #20):
 *  - Volume panel: on screens other than Now Playing (which has its own, Figure 4).
 *  - Away overlay (R7): dims after 10 s with nobody in front of the camera; "Paused" once
 *    the context pauses at 60 s. Phase 1 §1.6 wording.
 *  - Newcomer prompt (R3): another registered phone arrived; controls stay with the active
 *    user unless 👍 / ✓ within 5 s.
 *  - Connection banner: the bridge is up but the team server isn't (or went away after
 *    being live); retrying every 2 s like every module.
 */
import { AnimatePresence, motion } from 'framer-motion'
import { E } from '../components/Art'
import { useGestureEmoji } from '../components/useGestureEmoji'
import { useRecent } from '../components/useRecent'
import { useUser } from '../components/useUser'
import { TIMING } from '../config/context'
import { useConnection } from '../store/connection'
import { usePlayer } from '../store/player'
import { useSession } from '../store/session'
import { useUi } from '../store/ui'

function VolumePanel() {
  const screen = useSession(s => s.currentScreen)
  const volume = usePlayer(s => s.volume)
  const until = useUi(s => s.volumeHudUntil)
  const g = useGestureEmoji()
  const visible = useRecent(until ? until - TIMING.volumeHudMs : null, TIMING.volumeHudMs) && screen !== 'now_playing'
  return (
    <AnimatePresence>
      {visible && (
        <motion.div initial={{ opacity: 0, x: 20 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: 20 }}
          style={{ position: 'absolute', right: 30, top: 300, zIndex: 44, width: 110, height: 300, borderRadius: 60, background: 'rgba(22,24,31,.92)', border: '1px dashed var(--accent)', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'space-between', padding: '18px 0', color: 'var(--accent2)', fontWeight: 800, fontSize: 13 }}>
          ▲ louder
          <div style={{ textAlign: 'center' }}><E style={{ fontSize: 30 }}>{g('up')}</E><div style={{ fontSize: 26, color: '#fff', marginTop: 6 }}>{volume}%</div></div>
          ▼ softer
        </motion.div>
      )}
    </AnimatePresence>
  )
}

function AwayOverlay() {
  const overlay = useSession(s => s.overlay)
  const playing = usePlayer(s => s.playing)
  const g = useGestureEmoji()
  if (overlay !== 'away') return null
  return (
    <div style={{ position: 'absolute', inset: 0, zIndex: 50, background: 'rgba(5,6,9,.78)', display: 'grid', placeItems: 'center' }}>
      <div style={{ textAlign: 'center' }}>
        <E style={{ fontSize: 64 }}>{playing ? '🌙' : '⏸'}</E>
        <div style={{ fontSize: 40, fontWeight: 850, letterSpacing: -1, marginTop: 14 }}>{playing ? 'Nobody here' : 'Paused · nobody here'}</div>
        <div style={{ color: 'var(--muted)', fontSize: 18, marginTop: 10 }}>
          {playing ? `The music pauses after ${TIMING.awayPauseMs / 1000} s.` : 'Step back in front of the camera.'} Show <E>{g('play_pause')}</E> to resume.
        </div>
      </div>
    </div>
  )
}

function NewcomerPrompt() {
  const newcomerId = useSession(s => s.newcomer)
  const activeId = useSession(s => s.activeUserId)
  const newcomer = useUser(newcomerId)
  const active = useUser(activeId)
  const g = useGestureEmoji()
  return (
    <AnimatePresence>
      {newcomer && (
        <motion.div key={newcomer.id} initial={{ opacity: 0, y: -8 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }}
          style={{ position: 'absolute', top: 250, right: 18, width: 262, zIndex: 45, background: 'var(--panel)', border: '1px solid var(--accent)', borderRadius: 16, padding: 14, boxShadow: '0 10px 30px rgba(0,0,0,.45)' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
            <div className="av" style={{ width: 40, height: 40, background: newcomer.color, fontSize: 18 }}>{newcomer.name[0]}</div>
            <div><div style={{ fontWeight: 800, fontSize: 15 }}>📶 {newcomer.name} is nearby</div><div style={{ color: 'var(--muted)', fontSize: 12 }}>Controls stay with {active?.name ?? 'you'}</div></div>
          </div>
          <div className="chip hl" style={{ marginTop: 10, justifyContent: 'center' }}><E>{g('yes')}</E> to switch to {newcomer.name}</div>
          <div className="bar" style={{ height: 3, marginTop: 10, overflow: 'hidden' }}>
            <i style={{ width: '100%', background: 'var(--accent)', animation: `countdown ${TIMING.newcomerMs}ms linear forwards`, transformOrigin: 'left' }} />
          </div>
        </motion.div>
      )}
    </AnimatePresence>
  )
}

function ConnectionBanner() {
  const { bridge, server, contextLive } = useConnection()
  const text = bridge === 'open' && !server
    ? (contextLive ? 'Lost the Maestro server · retrying every 2 s' : 'Bridge running, Maestro server not reached · retrying every 2 s')
    : bridge === 'closed' && contextLive ? 'Lost the UI bridge · retrying every 2 s' : null
  if (!text) return null
  return (
    <div style={{ position: 'absolute', top: 12, left: '50%', transform: 'translateX(-50%)', zIndex: 46, background: 'rgba(255,181,71,.14)', border: '1px solid var(--warn)', color: 'var(--warn)', borderRadius: 999, padding: '6px 14px', fontSize: 12.5, fontWeight: 700 }}>
      ⚠ {text}
    </div>
  )
}

export function GlobalStates() {
  return (
    <>
      <VolumePanel />
      <NewcomerPrompt />
      <ConnectionBanner />
      <AwayOverlay />
    </>
  )
}
