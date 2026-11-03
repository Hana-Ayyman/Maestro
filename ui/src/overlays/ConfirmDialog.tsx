/**
 * Confirmation dialog (#19), Phase 1 §1.7: anything destructive waits for 👍 to confirm or
 * ✊ to cancel. The confirm button starts highlighted, so 👍 (select) confirms and ✊ (back)
 * cancels. The background dims, as in the mockups' modal (Figure 8).
 */
import { useEffect } from 'react'
import { E } from '../components/Art'
import { StagePortal } from '../components/StagePortal'
import { useFocusable } from '../components/useFocusable'
import { useGestureEmoji } from '../components/useGestureEmoji'
import { sound } from '../lib/sound'
import { pushBackHandler } from '../store/ui'
import { useOverlayScope } from './useOverlayScope'

const SCOPE = 'confirm'

function DialogButton({ id, label, onSelect, primary, autoFocus }: { id: string; label: string; onSelect: () => void; primary?: boolean; autoFocus?: boolean }) {
  const { ref, focused, props } = useFocusable(id, { scope: SCOPE, onSelect, autoFocus })
  return (
    <div ref={ref} {...props} className={focused ? 'target' : ''} style={{
      flex: 1, height: 64, borderRadius: 14, display: 'grid', placeItems: 'center', fontWeight: 800, fontSize: 16,
      background: primary ? 'var(--bad)' : 'var(--panel2)', color: primary ? '#fff' : 'var(--text)', border: '1px solid var(--line)',
    }}>{label}</div>
  )
}

export function ConfirmDialog({ icon, title, text, confirmLabel, onConfirm, onCancel }: {
  icon: string; title: string; text: string; confirmLabel: string; onConfirm: () => void; onCancel: () => void
}) {
  const g = useGestureEmoji()
  useOverlayScope(SCOPE)
  useEffect(() => {
    sound.warn()
    return pushBackHandler(onCancel)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  return (
    <StagePortal>
      <div className="dim" style={{ zIndex: 38 }} />
      <div className="modal" style={{ left: 470, top: 250, width: 500, padding: 28, zIndex: 39 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 14 }}>
          <E style={{ fontSize: 40 }}>{icon}</E>
          <div>
            <div style={{ fontSize: 12, color: 'var(--bad)', fontWeight: 800, letterSpacing: 1.2 }}>PLEASE CONFIRM</div>
            <div style={{ fontSize: 22, fontWeight: 800, marginTop: 4 }}>{title}</div>
          </div>
        </div>
        <div style={{ color: 'var(--muted)', fontSize: 14.5, marginTop: 12 }}>{text}</div>
        <div style={{ display: 'flex', gap: 12, marginTop: 22 }}>
          <DialogButton id="confirm-yes" label={`${g('yes')} ${confirmLabel}`} onSelect={onConfirm} primary autoFocus />
          <DialogButton id="confirm-no" label={`${g('back')} Keep it`} onSelect={onCancel} />
        </div>
      </div>
    </StagePortal>
  )
}
