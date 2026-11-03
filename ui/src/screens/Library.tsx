/**
 * Screen 5: Library. Ported from the mockups' S.library (Figure 6): the four tabs
 * (Playlists · Favorites · Artists · Recently added) and the 5-column grid of large tiles
 * with the "New playlist" tile first. Phase II: tabs and tiles are reached with the highlight
 * (the hover-to-scroll zone is gone: the list scrolls to follow the highlight); the book
 * shortcut and object badges are gone.
 */
import { useNavigate } from 'react-router-dom'
import { create } from 'zustand'
import { Art } from '../components/Art'
import { CardSkeleton, EmptyState } from '../components/Feedback'
import { useFocusable } from '../components/useFocusable'
import { useGestureEmoji } from '../components/useGestureEmoji'
import { SCREENS } from '../config/screens'
import { openOverlay } from '../input/controller'
import { useAsync } from '../lib/useAsync'
import * as api from '../services/api'
import { usePlayer } from '../store/player'
import { useDataVersion } from '../store/dataVersion'
import { useSession } from '../store/session'
import type { Playlist, Song } from '../types'
import { useSearchQuery } from './Search'

const TABS = ['Playlists', 'Favorites', 'Artists', 'Recently added'] as const
type Tab = (typeof TABS)[number]
const useTab = create<{ tab: Tab; set: (t: Tab) => void }>(set => ({ tab: 'Playlists', set: tab => set({ tab }) }))

function TabPill({ tab }: { tab: Tab }) {
  const { tab: active, set } = useTab()
  const { ref, focused, props } = useFocusable<HTMLSpanElement>(`lib-tab-${tab}`, { onSelect: () => set(tab) })
  return (
    <span ref={ref} {...props} className={`pill ${focused ? 'target' : ''}`}
      style={{ fontSize: 13, padding: '8px 14px', ...(active === tab ? { background: '#fff', color: '#000' } : {}) }}>{tab}</span>
  )
}

function Tile({ id, art, title, sub, onSelect, autoFocus, meta }: {
  id: string; art: number; title: string; sub: string; onSelect: () => void; autoFocus?: boolean; meta?: Record<string, unknown>
}) {
  const { ref, focused, props } = useFocusable(id, { onSelect, autoFocus, meta })
  return (
    <div ref={ref} {...props} className={`card ${focused ? 'target' : ''}`}>
      <Art i={art} size="fill" />
      <div className="t">{title}</div><div className="a">{sub}</div>
    </div>
  )
}

function NewPlaylistTile() {
  const navigate = useNavigate()
  const { ref, focused, props } = useFocusable('lib-new', { onSelect: () => openOverlay(navigate, `${SCREENS.add_to_playlist.route}/new`) })
  return (
    <div ref={ref} {...props} className={`card ${focused ? 'target' : ''}`} style={{ display: 'flex', flexDirection: 'column', justifyContent: 'center', alignItems: 'center', border: '2px dashed var(--line)' }}>
      <div style={{ width: '100%', aspectRatio: '1', borderRadius: 10, display: 'grid', placeItems: 'center', background: 'var(--panel2)', fontSize: 60, color: 'var(--accent2)', marginBottom: 12 }}>+</div>
      <div className="t">New playlist</div><div className="a">Name it with the keyboard</div>
    </div>
  )
}

export function Library() {
  const navigate = useNavigate()
  const g = useGestureEmoji()
  const userId = useSession(s => s.activeUserId) ?? 'guest'
  const tab = useTab(s => s.tab)
  const version = useDataVersion(s => s.version)
  const { data, loading } = useAsync(
    () => Promise.all([api.getPlaylists(userId), api.getFavoriteIds(userId)]),
    [userId, tab, version],
  )
  const [playlists, favoriteIds] = data ?? [[], []]
  const open = (p: Playlist) => navigate(`${SCREENS.playlist.route}/${p.id}`)
  const songsById = new Map<string, Song>()
  const { data: allSongs } = useAsync(async () => {
    const lists = await Promise.all(playlists.map(p => api.getPlaylist(userId, p.id)))
    return lists.flatMap(l => l?.songs ?? [])
  }, [userId, playlists.length, version])
  allSongs?.forEach(s => songsById.set(s.id, s))
  const favorites = favoriteIds.map(id => songsById.get(id)).filter((s): s is Song => !!s)
  const artists = [...new Set((allSongs ?? []).map(s => s.artist))].sort()
  const play = (list: Song[], i: number, label: string) => {
    usePlayer.getState().playQueue(list, i, label)
    navigate(SCREENS.now_playing.route)
  }

  return (
    <>
      <h1>Your Library</h1>
      <div className="sub">Move the highlight · {g('yes')} opens · Playlists, favourites and artists are yours alone</div>
      <div style={{ display: 'flex', gap: 8, marginTop: 18 }}>{TABS.map(t => <TabPill key={t} tab={t} />)}</div>
      <div className="grid" style={{ gridTemplateColumns: 'repeat(5,1fr)', marginTop: 22, width: 870, paddingBottom: 24 }}>
        {loading && !data && Array.from({ length: 10 }, (_, i) => <CardSkeleton key={i} />)}
        {data && tab === 'Playlists' && (
          <>
            {userId !== 'guest' && <NewPlaylistTile />}
            {playlists.map((p, i) => <Tile key={p.id} id={`lib-pl-${p.id}`} art={p.art} title={p.name} sub={`Playlist · ${p.songIds.length} songs`} onSelect={() => open(p)} autoFocus={i === 0} />)}
          </>
        )}
        {data && tab === 'Favorites' && favorites.map((s, i) => (
          <Tile key={s.id} id={`lib-fav-${s.id}`} art={s.art} title={s.title} sub={s.artist} meta={{ song: s }} onSelect={() => play(favorites, i, 'Favorites')} />
        ))}
        {data && tab === 'Artists' && artists.map(a => (
          <Tile key={a} id={`lib-artist-${a}`} art={a.length} title={a} sub="Artist · search their songs"
            onSelect={() => { useSearchQuery.getState().set(a.toLowerCase()); navigate(SCREENS.search.route) }} />
        ))}
        {data && tab === 'Recently added' && [...playlists].reverse().map(p => (
          <Tile key={p.id} id={`lib-recent-${p.id}`} art={p.art} title={p.name} sub={`Playlist · ${p.songIds.length} songs`} onSelect={() => open(p)} />
        ))}
      </div>
      {data && tab === 'Favorites' && !favorites.length && (
        <EmptyState icon="💜" title="No favourites yet" hint={`On Now Playing, show ${g('yes')} to add the song to Favorites.`} />
      )}
      {data && tab === 'Playlists' && !playlists.length && (
        <EmptyState icon="📚" title="No playlists yet" hint={`Move to “New playlist” and show ${g('yes')} to make one.`} />
      )}
    </>
  )
}
