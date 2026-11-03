/** Ported from the mockups' toast(em, txt, sm). Undo toasts get a 3 s countdown bar (Phase 1 §1.7).
 *  A new toast replaces the old one at once (no exit animation to wait for), so toasts never stack. */
import { motion } from 'framer-motion'
import { useUi } from '../store/ui'
import { E } from './Art'
import { useGestureEmoji } from './useGestureEmoji'

export function Toasts() {
  const toast = useUi(s => s.toast)
  const g = useGestureEmoji()
  if (!toast) return null
  // "✊ Undo / cancel" names the back gesture of the current mode (Z in Maestro mode).
  const small = toast.small?.replace('✊', g('back'))
  return (
    <motion.div
      key={toast.id}
      className="toast"
      initial={{ opacity: 0, y: 12, x: '-50%' }}
      animate={{ opacity: 1, y: 0, x: '-50%' }}
      transition={{ duration: 0.18 }}
      style={{ paddingBottom: toast.undo ? 16 : undefined }}
    >
      <E>{toast.emoji}</E> {toast.text}
      {small && <small>{small}</small>}
      {toast.undo && <span className="countdown"><i style={{ animationDuration: `${toast.ms}ms` }} /></span>}
    </motion.div>
  )
}
