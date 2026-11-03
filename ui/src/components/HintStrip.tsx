/**
 * Ported from the mockups' hints(chips, hl). The chips come from config/gestures.ts for the
 * current screen and mode, so they always show what actually works here (Phase 1 §1.9). The
 * chip for the gesture just recognised glows purple. The right-hand chip, "Voice backup" in
 * the mockups, now shows the mode switch (voice is not in Phase II).
 */
import { TIMING } from '../config/context'
import { HINTS, INTENT, MODES, MODE_SWITCH, GESTURES, gesturesFor, type Hint } from '../config/gestures'
import type { Screen } from '../input/messages'
import { useSession } from '../store/session'
import { E } from './Art'
import { useRecent } from './useRecent'

export function HintStrip({ screen, hints }: { screen: Screen | null; hints?: Hint[] }) {
  const mode = useSession(s => s.mode)
  const last = useSession(s => s.lastGesture)
  const fresh = useRecent(last?.at, TIMING.gestureFlashMs)
  const chips = hints ?? (screen ? HINTS[screen] : [])
  const other = mode === 'hand' ? 'maestro' : 'hand'

  return (
    <div className="hints">
      <span className="lbl">GESTURES</span>
      {chips.map(chip => {
        const emojis = chip.intents.flatMap(i => gesturesFor(i, mode)).map(g => GESTURES[g].emoji)
        if (!emojis.length) return null
        const hl = fresh && last && chip.intents.includes(INTENT[last.name])
        return (
          <span key={chip.label} className={`chip ${hl ? 'hl' : ''}`}>
            <E>{[...new Set(emojis)].join('')}</E> {chip.label}
          </span>
        )
      })}
      <span className="chip voice"><E>{MODE_SWITCH.emoji}</E> {MODE_SWITCH.label} <small>→ {MODES[other].label}</small></span>
    </div>
  )
}
