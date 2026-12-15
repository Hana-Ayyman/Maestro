/**
 * Screen 3: Now Playing. Ported from the mockups' S.now (Figure 4).
 * Every control is labelled with the gesture that triggers it, in the current mode.
 * Phase II: volume is point ↑ / ↓ (swipe ↑ / ↓ in Maestro mode) instead of the pinch, so the
 * mockups' "Pinch held" panel and louder/softer rail now follow the volume gesture; seek is
 * dropped. States: 3a playing · 3b volume panel · 3c liked + undo toast.
 */
import { AnimatePresence, motion } from 'framer-motion'
import { Art, E } from '../components/Art'
import { EmptyState } from '../components/Feedback'
import { fmt } from '../components/PlayerBar'
import { useGestureEmoji } from '../components/useGestureEmoji'
import { useRecent } from '../components/useRecent'
import { TIMING } from '../config/context'
import { usePlayer } from '../store/player'
import { useUi } from '../store/ui'

export function NowPlaying() {
  const g = useGestureEmoji()
  const song = usePlayer(s => s.queue[s.index] ?? null)
  const { playing, positionSec, volume, favorites, contextLabel } = usePlayer()
  const hudAt = useUi(s => s.volumeHudUntil)
  const volumeActive = useRecent(hudAt ? hudAt - TIMING.volumeHudMs : null, TIMING.volumeHudMs)

  if (!song) {
    return (
      <div style={{ marginTop: 120 }}>
        <EmptyState icon="🎵" title="Nothing playing" hint={`Go Home, move to a playlist and show ${g('yes')} to play it. ${g('play_pause')} resumes the last song.`} />
      </div>
    )
  }
  const liked = favorites.includes(song.id)

  return (
    <div style={{ position: 'absolute', inset: 0, padding: '28px 36px', background: 'radial-gradient(ellipse at 30% 30%,rgba(var(--accent-rgb),.35),transparent 60%)' }}>
      <div style={{ display: 'flex', gap: 48, alignItems: 'center', marginTop: 110 }}>
        <div style={{ position: 'relative' }}>
          <Art i={song.art} size={380} radius={18} />
          <div className="pill" style={{ position: 'absolute', left: 14, bottom: 14, background: 'rgba(0,0,0,.6)', color: '#fff' }}>
            <E>{g('yes')}</E> {liked ? 'In your Favorites' : 'Favorite this song'}
          </div>
        </div>
        <div style={{ width: 500 }}>
          <div style={{ color: 'var(--accent2)', fontWeight: 800, fontSize: 12, letterSpacing: 1.4 }}>
            NOW PLAYING{contextLabel ? ` · FROM “${contextLabel.toUpperCase()}”` : ''}
          </div>
          <div style={{ fontSize: 54, fontWeight: 850, letterSpacing: -1.6, marginTop: 10, lineHeight: 1.02 }}>{song.title}</div>
          <div style={{ fontSize: 20, color: 'var(--muted)', marginTop: 10 }}>{song.artist} · {song.album}</div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginTop: 30, fontSize: 13, color: 'var(--muted)' }}>
            <span>{fmt(positionSec)}</span>
            <div className="bar" style={{ flex: 1, height: 7 }}><i style={{ width: `${(positionSec / song.durationSec) * 100}%` }} /></div>
            <span>{fmt(song.durationSec)}</span>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 34, marginTop: 26, fontSize: 26, color: 'var(--muted)' }}>
            <div style={{ textAlign: 'center' }}><div>⤮</div></div>
            <div style={{ textAlign: 'center' }}><div>⏮</div><div style={{ fontSize: 11, marginTop: 6 }}><E>{g('left')}</E> previous</div></div>
            <div style={{ textAlign: 'center' }}>
              <div style={{ width: 76, height: 76, borderRadius: '50%', background: '#fff', color: '#000', display: 'grid', placeItems: 'center', fontSize: 26 }}>{playing ? '❚❚' : '▶'}</div>
              <div style={{ fontSize: 11, marginTop: 6 }}><E>{g('play_pause')}</E> {playing ? 'pause' : 'play'}</div>
            </div>
            <div style={{ textAlign: 'center' }}><div>⏭</div><div style={{ fontSize: 11, marginTop: 6 }}>next <E>{g('right')}</E></div></div>
            <div style={{ textAlign: 'center' }}>
              <E style={{ fontSize: 30 }}>{liked ? '💜' : '🤍'}</E>
              <div style={{ fontSize: 11, marginTop: 6 }}><E>{liked ? g('unlike') || g('yes') : g('yes')}</E> fav</div>
            </div>
          </div>
          <div style={{ marginTop: 30, background: 'var(--panel)', border: `1px solid ${volumeActive ? 'var(--accent)' : 'var(--line)'}`, borderRadius: 16, padding: '16px 18px', display: 'flex', alignItems: 'center', gap: 16, transition: 'border-color .2s' }}>
            <E style={{ fontSize: 30 }}>{g('up')}</E>
            <div style={{ flex: 1 }}>
              <div style={{ fontWeight: 750, fontSize: 14 }}>{volumeActive ? 'Volume changed' : 'Volume'} · {g('up')} louder · {g('down')} softer</div>
              <div style={{ color: 'var(--muted)', fontSize: 12, marginTop: 3 }}>Each gesture changes it by 10 %. Hold the pose still for half a second.</div>
              <div className="bar" style={{ height: 8, marginTop: 10 }}><i style={{ width: `${volume}%`, background: 'var(--accent2)', transition: 'width .2s' }} /></div>
            </div>
            <div style={{ fontSize: 26, fontWeight: 800 }}>{volume}%</div>
          </div>
        </div>
      </div>
      <AnimatePresence>
        {volumeActive && (
          <motion.div initial={{ opacity: 0, x: 20 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: 20 }}
            style={{ position: 'absolute', right: 30, top: 250, width: 110, height: 300, borderRadius: 60, background: 'rgba(124,92,255,.10)', border: '1px dashed var(--accent)', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'space-between', padding: '18px 0', color: 'var(--accent2)', fontWeight: 800, fontSize: 13 }}>
            ▲ louder<E style={{ fontSize: 34 }}>{g('up')}</E>▼ softer
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  )
}
