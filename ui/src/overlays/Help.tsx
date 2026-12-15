/**
 * Screen 8: Gesture help. Ported from the mockups' S.help (Figure 9): gesture cards in a
 * 5-column grid over a near-black dim, then three panels.
 * Phase II: the cards are the gestures of the current mode (8a hand / 8b Maestro), straight
 * from config/gestures.ts, plus the 🤟 mode-switch card (highlighted, as the mockups highlight
 * the 🤟 card). The panels "Show an object" and "Voice backup" become "Other mode" and
 * "Context". Opened from the sidebar's Help item or automatically on a user's first sign-in;
 * closed with ✊ / Z. The highlighted button asks the gesture module to switch mode (set_mode).
 */
import { E } from '../components/Art'
import { StagePortal } from '../components/StagePortal'
import { useFocusable } from '../components/useFocusable'
import { useGestureEmoji } from '../components/useGestureEmoji'
import { TIMING, timeOfDay } from '../config/context'
import { GESTURES, HAND_GESTURES, INTENT, INTENT_LABELS, MAESTRO_GESTURES, MODES, MODE_SWITCH, type Mode } from '../config/gestures'
import { makeMessage } from '../input/messages'
import { mockInput } from '../input/mockAdapter'
import { sendToServer } from '../input/wsAdapter'
import { useSession } from '../store/session'
import { useOverlayScope } from './useOverlayScope'

const SCOPE = 'modal'
const GESTURES_OF: Record<Mode, readonly (keyof typeof GESTURES)[]> = { hand: HAND_GESTURES, maestro: MAESTRO_GESTURES }

function SwitchModeButton({ to }: { to: Mode }) {
  const { ref, focused, props } = useFocusable<HTMLSpanElement>('help-switch-mode', {
    scope: SCOPE, autoFocus: true,
    // Ask the gesture module (it answers with mode_changed). Offline, play its answer locally.
    onSelect: () => { if (!sendToServer(makeMessage('set_mode', 'ui', { mode: to }))) mockInput.switchMode(to) },
  })
  return (
    <span ref={ref} {...props} className={`pill ${focused ? 'target' : ''}`} style={{ fontSize: 14, padding: '10px 16px', background: 'var(--accent)', color: '#fff' }}>
      <E>{MODES[to].emoji}</E> Switch to {MODES[to].label}
    </span>
  )
}

export function Help() {
  const g = useGestureEmoji()
  const mode = useSession(s => s.mode)
  const other: Mode = mode === 'hand' ? 'maestro' : 'hand'
  useOverlayScope(SCOPE)
  const cards = GESTURES_OF[mode].map(name => ({ emoji: GESTURES[name].emoji, action: INTENT_LABELS[INTENT[name]], how: GESTURES[name].how, accent: false }))
  cards.push({ emoji: MODE_SWITCH.emoji, action: `Switch to ${MODES[other].label}`, how: MODE_SWITCH.how, accent: true })

  return (
    <StagePortal>
      <div className="dim" style={{ background: 'rgba(5,6,9,.95)' }} />
      <div style={{ position: 'absolute', inset: '40px 60px 40px 60px', zIndex: 36 }}>
        <div style={{ display: 'flex', alignItems: 'baseline', gap: 16 }}>
          {/* The guide sits on a 95 % black layer in every theme, so its header uses fixed light colours. */}
          <h1 style={{ fontSize: 38, fontWeight: 850, letterSpacing: -1, color: '#F2F3F7' }}>Gesture guide</h1>
          <span style={{ color: '#B4B9C8' }}>{MODES[mode].emoji} {MODES[mode].label} · {g('back')} to close</span>
          <span style={{ marginLeft: 'auto' }}><SwitchModeButton to={other} /></span>
        </div>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(5,1fr)', gap: 14, marginTop: 22 }}>
          {cards.map(c => (
            <div key={c.emoji + c.action} style={{ background: 'var(--panel)', border: `1px solid ${c.accent ? 'var(--accent)' : 'var(--line)'}`, borderRadius: 16, padding: 16, height: 158 }}>
              <E style={{ fontSize: 40 }}>{c.emoji}</E>
              <div style={{ fontWeight: 800, fontSize: 15, marginTop: 10 }}>{c.action}</div>
              <div style={{ color: 'var(--muted)', fontSize: 12.5, marginTop: 5 }}>{c.how}</div>
            </div>
          ))}
        </div>
        <div style={{ display: 'grid', gridTemplateColumns: '1.1fr 1fr 1fr', gap: 14, marginTop: 16 }}>
          <div style={{ background: 'var(--panel)', borderRadius: 16, padding: 16 }}>
            <div style={{ fontSize: 12, fontWeight: 800, letterSpacing: 1.2, color: 'var(--accent2)' }}>OTHER MODE · {MODES[other].label.toUpperCase()}</div>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '8px 14px', marginTop: 10, fontSize: 13.5 }}>
              {GESTURES_OF[other].map(name => (
                <div key={name}><E>{GESTURES[name].emoji}</E> <b>{GESTURES[name].label}</b> <span style={{ color: 'var(--muted)' }}>→ {INTENT_LABELS[INTENT[name]].split(' · ')[0]}</span></div>
              ))}
            </div>
          </div>
          <div style={{ background: 'var(--panel)', borderRadius: 16, padding: 16 }}>
            <div style={{ fontSize: 12, fontWeight: 800, letterSpacing: 1.2, color: 'var(--ok)' }}>CONTEXT · MAESTRO ADAPTS</div>
            <div style={{ marginTop: 10, fontSize: 13.5, lineHeight: 1.75, color: 'var(--muted)' }}>
              📶🙂 <b style={{ color: 'var(--text)' }}>Your phone or your face</b> signs you in and out<br />
              🕒 <b style={{ color: 'var(--text)' }}>{timeOfDay().greeting}</b>: Home suggests {timeOfDay().playlist}; colours follow the time of day and your profile<br />
              ☕ Cup → Study Focus · 🥤 bottle → Workout · 📱 phone held up → pause<br />
              ⭕ Draw a circle with the cup or bottle → play / pause<br />
              😊 Your mood tints the screen and suggests a playlist<br />
              👀 Look at an item to highlight it (after calibrating), then {g('yes')}<br />
              👋 Step away: dims at {TIMING.awayDimMs / 1000} s, pauses at {TIMING.awayPauseMs / 1000} s<br />
              👥 Someone else nearby: {g('yes')} to switch to them
            </div>
          </div>
          <div style={{ background: 'var(--panel)', borderRadius: 16, padding: 16 }}>
            <div style={{ fontSize: 12, fontWeight: 800, letterSpacing: 1.2, color: 'var(--warn)' }}>TRACKING TIPS</div>
            <div style={{ marginTop: 10, fontSize: 13.5, lineHeight: 1.75, color: 'var(--muted)' }}>
              Sit 0.5–1.5 m from the camera<br />
              Hand mode: hold a pose still for ½ s (the fist for 1 s); keep holding 👈 👉 ☝️ 👇 to repeat; a moving hand never fires<br />
              Maestro mode: hold your fingertip still until READY, then draw with your finger<br />
              Show the gesture again to repeat it
            </div>
          </div>
        </div>
      </div>
    </StagePortal>
  )
}
