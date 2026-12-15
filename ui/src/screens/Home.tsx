/**
 * Screen 2: Home. Ported from the mockups' S.home (Figure 3).
 * Phase II: the greeting and the suggested playlist come from the context (R8, time of
 * day), replacing the cup → Chill object shortcut; the suggested tile starts highlighted
 * and carries a "… pick" badge where the mockups showed "☕ object".
 * Content is the signed-in user's own (quick picks, recently played, playlists).
 */
import { Navigate, useNavigate } from 'react-router-dom'
import { Art } from '../components/Art'
import { CardSkeleton, EmptyState, Skeleton } from '../components/Feedback'
import { useFocusable } from '../components/useFocusable'
import { useGestureEmoji } from '../components/useGestureEmoji'
import { useUser } from '../components/useUser'
import { timeOfDay } from '../config/context'
import { SCREENS } from '../config/screens'
import { useAsync } from '../lib/useAsync'
import { attentionFor } from '../store/gaze'

/**
 * R14 (adaptive gaze): quick picks the user has looked at most come first, after the
 * context's suggested pick, which keeps the first place. Order is fixed when Home loads,
 * so tiles never jump while you look at them.
 */
function orderByAttention(picks: Playlist[], userId: string | null, suggested: string | null) {
  const attention = attentionFor(userId)
  const ms = (p: Playlist) => Object.entries(attention).filter(([id]) => id.includes(p.id)).reduce((t, [, v]) => t + v, 0)
  if (!picks.some(p => ms(p) > 0)) return picks
  return [...picks].sort((a, b) => Number(b.name === suggested) - Number(a.name === suggested) || ms(b) - ms(a))
}
import * as api from '../services/api'
import { usePlayer } from '../store/player'
import { useDataVersion } from '../store/dataVersion'
import { useSession } from '../store/session'
import type { Playlist, Song } from '../types'

const TOD_ICON = { morning: '☀️', afternoon: '🏃', evening: '🌙', night: '🌌' } as const

function QuickPick({ p, suggested, todLabel }: { p: Playlist; suggested: boolean; todLabel: string }) {
  const navigate = useNavigate()
  const { ref, focused, props } = useFocusable(`home-pick-${p.id}`, { onSelect: () => navigate(`${SCREENS.playlist.route}/${p.id}`), autoFocus: suggested })
  return (
    <div ref={ref} {...props} className={focused ? 'target' : ''} style={{ display: 'flex', alignItems: 'center', gap: 14, background: 'var(--panel2)', borderRadius: 10, overflow: 'hidden', height: 64, paddingRight: 14 }}>
      <Art i={p.art} size={64} radius={1} />
      <b style={{ fontSize: 15 }}>{p.name}</b>
      {suggested && <span className="pill" style={{ marginLeft: 'auto' }}>{todLabel}</span>}
    </div>
  )
}

function RecentCard({ song, list, index }: { song: Song; list: Song[]; index: number }) {
  const navigate = useNavigate()
  const { ref, focused, props } = useFocusable(`home-recent-${song.id}`, {
    meta: { song },
    onSelect: () => {
      usePlayer.getState().playQueue(list, index, 'Recently played')
      navigate(SCREENS.now_playing.route)
    },
  })
  return (
    <div ref={ref} {...props} className={`card ${focused ? 'target' : ''}`}>
      <Art i={song.art} size="fill" />
      <div className="t">{song.title}</div><div className="a">{song.artist}</div>
    </div>
  )
}

function PlaylistCard({ p }: { p: Playlist }) {
  const navigate = useNavigate()
  const { ref, focused, props } = useFocusable(`home-pl-${p.id}`, { onSelect: () => navigate(`${SCREENS.playlist.route}/${p.id}`) })
  return (
    <div ref={ref} {...props} className={`card ${focused ? 'target' : ''}`}>
      <Art i={p.art} size="fill" />
      <div className="t">{p.name}</div><div className="a">Playlist · {p.songIds.length} songs</div>
    </div>
  )
}

export function Home() {
  const userId = useSession(s => s.activeUserId)
  const greeting = useSession(s => s.greeting)
  const suggested = useSession(s => s.suggested)
  const user = useUser(userId)
  const g = useGestureEmoji()
  const tod = timeOfDay()
  const pick = suggested ?? tod.playlist
  const version = useDataVersion(s => s.version)
  const { data, loading } = useAsync(() => (userId ? api.getHome(userId, pick) : Promise.resolve(null)), [userId, pick, version])

  if (!userId) return <Navigate to={SCREENS.users.route} replace />
  const todLabel = `${TOD_ICON[tod.tod]} ${tod.tod} pick`

  return (
    <>
      <h1>{greeting ?? tod.greeting}, {user?.name ?? ''}</h1>
      <div className="sub">
        {userId === 'guest' ? 'Guest · nothing is saved' : 'Signed in by your phone'} · Your {tod.tod} pick is <b style={{ color: 'var(--text)' }}>{pick}</b> · {g('yes')} to open it
      </div>

      {/* 860 (mockups: 880) leaves room for the highlight's glow beside the tracking card. */}
      <div className="grid" style={{ gridTemplateColumns: 'repeat(3,1fr)', gap: 12, marginTop: 22, width: 860 }}>
        {loading && !data
          ? Array.from({ length: 6 }, (_, i) => <Skeleton key={i} w="100%" h={64} />)
          : orderByAttention(data?.quickPicks ?? [], userId, pick).map(p => <QuickPick key={p.id} p={p} suggested={p.name === pick} todLabel={todLabel} />)}
      </div>

      <h2>Recently played</h2>
      {loading && !data ? (
        <div className="grid" style={{ gridTemplateColumns: 'repeat(6,1fr)' }}>{Array.from({ length: 6 }, (_, i) => <CardSkeleton key={i} />)}</div>
      ) : data?.recentlyPlayed.length ? (
        <div className="grid" style={{ gridTemplateColumns: 'repeat(6,1fr)' }}>
          {data.recentlyPlayed.slice(0, 6).map((s, i) => <RecentCard key={s.id} song={s} list={data.recentlyPlayed} index={i} />)}
        </div>
      ) : (
        <EmptyState icon="🎧" title="Nothing played yet" hint={userId === 'guest'
          ? `Guests start with no music. Have a profile? Open Set up in the sidebar and add your face to sign in as yourself.`
          : `Move to a playlist above and show ${g('yes')} to start listening.`} />
      )}

      {!!data?.playlists.length && (
        <>
          <h2>Your playlists</h2>
          <div className="grid" style={{ gridTemplateColumns: 'repeat(6,1fr)', paddingBottom: 24 }}>
            {data.playlists.map(p => <PlaylistCard key={p.id} p={p} />)}
          </div>
        </>
      )}
    </>
  )
}
