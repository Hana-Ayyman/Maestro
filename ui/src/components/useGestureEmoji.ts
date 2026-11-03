import { GESTURES, gesturesFor, type Intent } from '../config/gestures'
import { useSession } from '../store/session'

/** The emoji for an intent in the current mode (👍 in hand mode, ✔️ in Maestro mode), for inline gesture labels. */
export function useGestureEmoji(): (intent: Intent) => string {
  const mode = useSession(s => s.mode)
  return intent => gesturesFor(intent, mode).map(g => GESTURES[g].emoji).join('')
}
