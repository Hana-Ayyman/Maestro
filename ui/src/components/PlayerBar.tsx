/**
 * Ported from the mockups' player(o). Selecting the song area opens Now Playing (Phase 1
 * §1.10, "Select the player bar"). The volume icon shows the volume gesture of the current
 * mode (☝️ / ⬆️) where the mockups showed the pinch 🤏.
 */
import { useNavigate } from 'react-router-dom'
import { GESTURES, gesturesFor } from '../config/gestures'
import { SCREENS } from '../config/screens'
import { usePlayer } from '../store/player'
import { useSession } from '../store/session'
import { Art, E } from './Art'
import { useFocusable } from './useFocusable'

export const fmt = (sec: number) => `${Math.floor(sec / 60)}:${String(Math.floor(sec % 60)).padStart(2, '0')}`

export function PlayerBar() {
  const navigate = useNavigate()
  const song = usePlayer(s => s.queue[s.index] ?? null)
  const { playing, positionSec, volume, favorites } = usePlayer()
  const mode = useSession(s => s.mode)
  const { ref, focused, props } = useFocusable('player-bar', { onSelect: () => song && navigate(SCREENS.now_playing.route) })
  const volEmoji = GESTURES[gesturesFor('up', mode)[0]].emoji

  return (
    <div className="player">
      <div ref={ref} {...props} className={`np ${focused ? 'target' : ''}`} style={{ borderRadius: 10, padding: 4 }}>
        {song ? <Art i={song.art} size={56} /> : <div className="art" style={{ width: 56, height: 56, background: 'var(--panel2)' }} />}
        <div>
          <div className="t">{song?.title ?? 'Nothing playing'}</div>
          <div className="a">{song?.artist ?? 'Pick a song or playlist'}</div>
        </div>
        {song && <E className="" style={{ marginLeft: 10, fontSize: 18 }}>{favorites.includes(song.id) ? '💜' : '🤍'}</E>}
      </div>
      <div className="ctrls">
        <div className="btns"><span>⤮</span><span>⏮</span><span className="pp">{playing ? '❚❚' : '▶'}</span><span>⏭</span><span>↻</span></div>
        <div className="prog">
          <span>{fmt(positionSec)}</span>
          <div className="bar"><i style={{ width: song ? `${(positionSec / song.durationSec) * 100}%` : 0 }} /></div>
          <span>{song ? fmt(song.durationSec) : '0:00'}</span>
        </div>
      </div>
      <div className="vol">
        <E>{volEmoji}</E> <E>🔊</E>
        <div className="bar"><i style={{ width: `${volume}%`, background: 'var(--accent2)' }} /></div>
        <span>{volume}%</span>
      </div>
    </div>
  )
}
