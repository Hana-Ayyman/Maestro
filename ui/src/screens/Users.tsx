/**
 * Screen 1: Who's listening? Ported from the mockups' S.users (Figure 2).
 * Phase II: a registered phone nearby signs its owner in automatically (context rule R2),
 * so the printed-card toast and "Card #n" become phone status. A profile can still be
 * chosen by hand: move the highlight and show 👍 / ✓ (R6 for Guest).
 * States: 1a default · 1b "Phone found" (toast from load_content) · 1c nobody nearby.
 */
import { useNavigate } from 'react-router-dom'
import { E } from '../components/Art'
import { useFocusable } from '../components/useFocusable'
import { useGestureEmoji } from '../components/useGestureEmoji'
import { signInLocally } from '../input/controller'
import { useAsync } from '../lib/useAsync'
import * as api from '../services/api'
import { useSession } from '../store/session'
import type { User } from '../types'

function Profile({ user, autoFocus }: { user: User; autoFocus: boolean }) {
  const navigate = useNavigate()
  const rssi = useSession(s => s.nearby[user.id])
  const nearby = useSession(s => user.id in s.nearby)
  const { ref, focused, props } = useFocusable(`user-${user.id}`, { onSelect: () => signInLocally(navigate, user.id, user.name), autoFocus })
  const guest = user.id === 'guest'
  return (
    <div style={{ textAlign: 'center', width: 150 }}>
      <div ref={ref} {...props} className={`av ${focused ? 'target' : ''}`}
        style={{ width: 150, height: 150, fontSize: 56, background: user.color, border: guest ? '2px dashed #6B7084' : undefined, position: 'relative' }}>
        {guest ? <E>👤</E> : user.name[0]}
        {nearby && <span className="pill" style={{ position: 'absolute', bottom: -6, right: -6, background: 'var(--ok)', color: '#06281b' }}>📶</span>}
      </div>
      <div style={{ marginTop: 16, fontWeight: 700, fontSize: 18 }}>{user.name}</div>
      <div style={{ color: nearby ? 'var(--ok)' : 'var(--dim)', fontSize: 12.5, marginTop: 4 }}>
        {guest ? 'No history saved' : nearby ? `Phone nearby${rssi != null ? ` · ${rssi} dBm` : ''}` : 'Phone not nearby'}
      </div>
    </div>
  )
}

export function Users() {
  const g = useGestureEmoji()
  const nearby = useSession(s => s.nearby)
  const { data } = useAsync(() => Promise.all([api.getUsers(), api.getUser('guest')]), [])
  const all = data ? [...data[0], ...(data[1] ? [data[1]] : [])] : []
  const start = all.find(u => u.id in nearby)?.id ?? all[0]?.id

  return (
    <>
      <div style={{ position: 'absolute', inset: 0, background: 'radial-gradient(ellipse at 50% 0%,var(--hero) 0,var(--bg) 60%)' }} />
      <div className="logo" style={{ position: 'absolute', left: 40, top: 32 }}><div className="mark"><E>🎼</E></div>Maestro</div>
      <div style={{ position: 'absolute', left: 0, right: 0, top: 150, textAlign: 'center' }}>
        <h1 style={{ fontSize: 46, letterSpacing: -1.2, fontWeight: 800 }}>Who’s listening?</h1>
        <div className="sub" style={{ fontSize: 17, marginTop: 10 }}>
          {Object.keys(nearby).length
            ? 'Your phone signs you in. Or look at the camera, or move to your profile and show ' + g('yes')
            : 'Look at the camera or bring your phone to sign in. Or move to your profile and show ' + g('yes')}
        </div>
      </div>
      <div style={{ position: 'absolute', left: 0, right: 0, top: 310, display: 'flex', justifyContent: 'center', gap: 34 }}>
        {all.map(u => <Profile key={u.id} user={u} autoFocus={u.id === start} />)}
      </div>
      <div style={{ position: 'absolute', left: 0, right: 0, bottom: 36, display: 'flex', justifyContent: 'center', gap: 10 }}>
        <span className="chip hl"><E>📶</E> Bring your phone <small>instant sign-in</small></span>
        <span className="chip"><E>{g('left') + g('right')}</E> Move</span>
        <span className="chip"><E>{g('yes')}</E> Select profile</span>
        <span className="chip"><E>🤟</E> Hold 1.5s <small>switch mode</small></span>
      </div>
    </>
  )
}
