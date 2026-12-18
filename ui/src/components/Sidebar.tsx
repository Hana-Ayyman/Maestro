/**
 * Ported from the mockups' side(active). Phase II changes: the object badges (📖 book,
 * ☕ cup, 🧴 bottle) are gone, Help is a sidebar item (🤟 now switches mode), and the user
 * chip shows the phone that signed the user in instead of "Show your card to switch".
 */
import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { SCREENS, SETUP_ROUTE } from '../config/screens'
import { openOverlay } from '../input/controller'
import * as api from '../services/api'
import { useDataVersion } from '../store/dataVersion'
import { useGaze } from '../store/gaze'
import { useSession } from '../store/session'
import type { Playlist } from '../types'
import { Art, E } from './Art'
import { useFocusable } from './useFocusable'
import { useUser } from './useUser'

type NavKey = 'home' | 'search' | 'library' | 'help' | 'setup'
const NAV: [NavKey, string, string][] = [['home', 'Home', '🏠'], ['search', 'Search', '🔍'], ['library', 'Library', '📚'], ['help', 'Help', '🤟'], ['setup', 'Set up', '⚙️']]

function NavItem({ k, label, icon, active }: { k: NavKey; label: string; icon: string; active: boolean }) {
  const navigate = useNavigate()
  const { ref, focused, props } = useFocusable<HTMLAnchorElement>(`side-${k}`, {
    // Help is an overlay over the current screen (Figure 9); the rest are screens.
    onSelect: () => (k === 'help' ? openOverlay(navigate, SCREENS.help.route) : navigate(k === 'setup' ? SETUP_ROUTE : SCREENS[k].route)),
  })
  return <a ref={ref} {...props} className={`${active ? 'act' : ''} ${focused ? 'target' : ''}`}><E>{icon}</E> {label}</a>
}

/** Turns the live gaze heat layer on and off (GazeHeat). */
function HeatToggle() {
  const heat = useGaze(s => s.heat)
  const { ref, focused, props } = useFocusable<HTMLAnchorElement>('side-heat', { onSelect: () => useGaze.getState().set({ heat: !useGaze.getState().heat }) })
  return <a ref={ref} {...props} className={`${heat ? 'act' : ''} ${focused ? 'target' : ''}`}><E>🔥</E> Live heat{heat ? ': on' : ''}</a>
}

function PlaylistItem({ p }: { p: Playlist }) {
  const navigate = useNavigate()
  const { ref, focused, props } = useFocusable(`side-pl-${p.id}`, { onSelect: () => navigate(`${SCREENS.playlist.route}/${p.id}`) })
  return <div ref={ref} {...props} className={`pl-mini ${focused ? 'target' : ''}`} style={{ borderRadius: 10 }}><Art i={p.art} size={30} radius={6} />{p.name}</div>
}

export function Sidebar({ active }: { active: NavKey | null }) {
  const userId = useSession(s => s.activeUserId)
  const nearby = useSession(s => s.nearby)
  const [playlists, setPlaylists] = useState<Playlist[]>([])
  const version = useDataVersion(s => s.version)
  useEffect(() => {
    let live = true
    if (userId) void api.getPlaylists(userId).then(p => live && setPlaylists(p.slice(0, 5)))
    return () => { live = false }
  }, [userId, version])
  const user = useUser(userId)
  const phoneNearby = !!userId && userId in nearby

  return (
    <div className="side">
      <div className="logo"><div className="mark"><E>🎼</E></div>Maestro</div>
      <div className="nav">{NAV.map(([k, label, icon]) => <NavItem key={k} k={k} label={label} icon={icon} active={active === k} />)}<HeatToggle /></div>
      <h6>YOUR PLAYLISTS</h6>
      {playlists.map(p => <PlaylistItem key={p.id} p={p} />)}
      <div className="userchip">
        <div className="av" style={{ width: 36, height: 36, background: user?.color ?? '#3A3D4C' }}>{user ? (user.card ? user.name[0] : <E>👤</E>) : '?'}</div>
        <div>
          <div style={{ fontWeight: 700, fontSize: 14 }}>{user?.name ?? 'Nobody signed in'}</div>
          <div style={{ color: phoneNearby ? 'var(--ok)' : 'var(--dim)', fontSize: 11.5 }}>
            {userId === 'guest' ? 'Saves nothing' : phoneNearby ? '📶 Phone nearby' : 'Phone not in range'}
          </div>
        </div>
      </div>
    </div>
  )
}
