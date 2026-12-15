/**
 * Screen 6: Playlist view (also Favorites). Ported from the mockups' S.playlist (Figure 7).
 * Phase II: the highlight moves row by row (☝️ ↑ / ↓); each row is [song][♥][＋] and 👉 / 👈
 * moves onto the ♥ and ＋ cells (the mockups' inline "👍 fav · ✌️ add to…" hint). 👍 / ✓ on a row
 * plays it; on ♥ it toggles the favourite (with undo); on ＋ it opens Add to playlist.
 * Play all starts highlighted. Delete asks 👍 / ✊ first and can be undone for 3 s.
 * States: 6a default · 6b row highlighted · 6c "added to Favorites · ✊ Undo · 3s" · 6d delete confirmation.
 */
import { useState, type CSSProperties, type ReactNode } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { Art, E, artColor } from '../components/Art'
import { EmptyState, RowSkeleton, Skeleton } from '../components/Feedback'
import { fmt } from '../components/PlayerBar'
import { useFocusable } from '../components/useFocusable'
import { useGestureEmoji } from '../components/useGestureEmoji'
import { useUser } from '../components/useUser'
import { SCREENS } from '../config/screens'
import { openOverlay } from '../input/controller'
import { useAsync } from '../lib/useAsync'
import { sound } from '../lib/sound'
import { ConfirmDialog } from '../overlays/ConfirmDialog'
import { RenamePlaylist } from '../overlays/RenamePlaylist'
import * as api from '../services/api'
import { usePlayer } from '../store/player'
import { useDataVersion } from '../store/dataVersion'
import { useSession } from '../store/session'
import { useUi } from '../store/ui'
import type { Playlist, Song } from '../types'

function HeaderButton({ id, children, onSelect, autoFocus, style }: { id: string; children: ReactNode; onSelect: () => void; autoFocus?: boolean; style?: CSSProperties }) {
  const { ref, focused, props } = useFocusable<HTMLSpanElement>(id, { onSelect, autoFocus })
  return <span ref={ref} {...props} className={`pill ${focused ? 'target' : ''}`} style={{ fontSize: 13, padding: '8px 14px', ...style }}>{children}</span>
}

function Cell({ id, song, label, onSelect }: { id: string; song: Song; label: string; onSelect: () => void }) {
  const { ref, focused, props } = useFocusable<HTMLSpanElement>(id, { onSelect, meta: { song } })
  return <span ref={ref} {...props} className={`pill ${focused ? 'target' : ''}`} style={{ padding: '6px 11px', fontSize: 13 }}>{label}</span>
}

function Row({ song, n, list, playlist }: { song: Song; n: number; list: Song[]; playlist: Playlist }) {
  const navigate = useNavigate()
  const g = useGestureEmoji()
  const playingId = usePlayer(s => (s.playing ? s.queue[s.index]?.id : undefined))
  const liked = usePlayer(s => s.favorites.includes(song.id))
  const row = useFocusable<HTMLTableRowElement>(`pl-row-${song.id}`, {
    meta: { song },
    onSelect: () => {
      usePlayer.getState().playQueue(list, n, playlist.name, playlist.id)
      navigate(SCREENS.now_playing.route)
    },
  })
  const playing = playingId === song.id
  return (
    <tr ref={row.ref} {...row.props} className={`${row.focused ? 'cur' : ''} ${playing ? 'playing' : ''}`}>
      <td>{playing ? <span style={{ color: 'var(--ok)' }}>▶</span> : n + 1}</td>
      <td className="tt">
        <Art i={song.art} size={38} radius={5} />
        <div>{song.title}<div style={{ color: 'var(--muted)', fontWeight: 500, fontSize: 12 }}>{song.artist}</div></div>
        {row.focused && <span className="pill" style={{ marginLeft: 14, background: 'var(--accent)', color: '#fff' }}><E>{g('yes')}</E> play · <E>{g('right')}</E> ♥ / ＋</span>}
      </td>
      <td>{song.album}</td>
      <td>{(n % 7) + 2} days ago</td>
      <td>{fmt(song.durationSec)}</td>
      <td style={{ whiteSpace: 'nowrap' }}>
        <Cell id={`pl-fav-${song.id}`} song={song} label={liked ? '💜' : '🤍'} onSelect={() => void usePlayer.getState().setLiked(!liked, song)} />{' '}
        <Cell id={`pl-add-${song.id}`} song={song} label="＋" onSelect={() => openOverlay(navigate, `${SCREENS.add_to_playlist.route}/${song.id}`)} />
      </td>
    </tr>
  )
}

export function PlaylistView() {
  const { id = '' } = useParams()
  const navigate = useNavigate()
  const g = useGestureEmoji()
  const userId = useSession(s => s.activeUserId) ?? 'guest'
  const owner = useUser(userId)
  const version = useDataVersion(s => s.version)
  const { data, loading } = useAsync(() => api.getPlaylist(userId, id), [userId, id, version])
  const [confirming, setConfirming] = useState(false)
  const [renaming, setRenaming] = useState(false)

  if (loading && !data) {
    return (
      <div style={{ paddingTop: 28 }}>
        <div style={{ display: 'flex', gap: 26, alignItems: 'flex-end' }}><Skeleton w={190} h={190} r={12} /><div><Skeleton w={320} h={60} /><Skeleton w={200} h={14} style={{ marginTop: 12 }} /></div></div>
        <div style={{ width: 900, marginTop: 24 }}><RowSkeleton rows={6} /></div>
      </div>
    )
  }
  if (!data) {
    return <div style={{ marginTop: 60 }}><EmptyState icon="🗂️" title="Playlist not found" hint={`Show ${g('back')} to go back.`} /></div>
  }
  const { playlist, songs } = data
  const minutes = Math.round(songs.reduce((t, s) => t + s.durationSec, 0) / 60)
  const length = minutes >= 60 ? `${Math.floor(minutes / 60)} h ${minutes % 60} min` : `${minutes} min`
  const playAll = (shuffle: boolean) => {
    if (!songs.length) return
    const list = shuffle ? [...songs].sort(() => Math.random() - 0.5) : songs
    usePlayer.getState().playQueue(list, 0, playlist.name, playlist.id)
    navigate(SCREENS.now_playing.route)
  }
  const remove = async () => {
    setConfirming(false)
    const deleted = await api.deletePlaylist(userId, playlist.id)
    if (!deleted) return
    sound.chime()
    useUi.getState().showToast({
      emoji: '🗑️', text: `Deleted “${playlist.name}”`, small: '✊ Undo · 3s',
      undo: () => void api.restorePlaylist(deleted).then(() => useUi.getState().showToast({ emoji: '↩️', text: `Restored “${playlist.name}”` })),
    })
    navigate(SCREENS.library.route, { replace: true })
  }

  return (
    <div style={{ marginTop: -28 }}>
      <div style={{ margin: '0 -36px', padding: '28px 36px 22px', background: `linear-gradient(180deg,${artColor(playlist.art)}73,transparent)`, display: 'flex', alignItems: 'flex-end', gap: 26 }}>
        <Art i={playlist.art} size={190} radius={12} />
        <div>
          <div style={{ fontSize: 12, fontWeight: 800, letterSpacing: 1.3 }}>{playlist.kind === 'favorites' ? 'YOUR FAVORITES' : 'PLAYLIST'}</div>
          <div style={{ fontSize: 64, fontWeight: 850, letterSpacing: -2, lineHeight: 1.05, marginTop: 6 }}>{playlist.name}</div>
          <div className="sub">{owner?.name ?? ''} · {songs.length} songs · {length}</div>
          <div style={{ display: 'flex', gap: 10, marginTop: 14 }}>
            <HeaderButton id="pl-play-all" autoFocus onSelect={() => playAll(false)} style={{ background: 'var(--ok)', color: '#06281b' }}><E>{g('yes')}</E> Play all</HeaderButton>
            <HeaderButton id="pl-shuffle" onSelect={() => playAll(true)}>⤮ Shuffle</HeaderButton>
            {playlist.kind === 'normal' && userId !== 'guest' && (
              <HeaderButton id="pl-rename" onSelect={() => setRenaming(true)}><E>✏️</E> Rename</HeaderButton>
            )}
            {playlist.kind === 'normal' && userId !== 'guest' && (
              <HeaderButton id="pl-delete" onSelect={() => setConfirming(true)}><E>🗑️</E> Delete playlist</HeaderButton>
            )}
          </div>
        </div>
      </div>
      {songs.length ? (
        <table className="tl" style={{ width: 900 }}>
          <thead><tr><th style={{ width: 40 }}>#</th><th>TITLE</th><th>ALBUM</th><th>ADDED</th><th style={{ width: 70 }}>⏱</th><th style={{ width: 100 }}>♥ · ＋</th></tr></thead>
          <tbody>{songs.map((s, i) => <Row key={s.id} song={s} n={i} list={songs} playlist={playlist} />)}</tbody>
        </table>
      ) : (
        <div style={{ marginTop: 20 }}>
          <EmptyState icon={playlist.kind === 'favorites' ? '💜' : '🎶'} title={playlist.kind === 'favorites' ? 'No favourites yet' : 'This playlist is empty'}
            hint={playlist.kind === 'favorites' ? `On Now Playing, show ${g('yes')} to add a song here.` : `Open Search, move to a song's ＋ and show ${g('yes')} to add it here.`} />
        </div>
      )}
      {renaming && <RenamePlaylist playlist={playlist} userId={userId} onClose={() => setRenaming(false)} />}
      {confirming && (
        <ConfirmDialog icon="🗑️" title={`Delete “${playlist.name}”?`} text={`${songs.length} songs. You can undo for 3 seconds after deleting.`}
          confirmLabel="Delete" onConfirm={() => void remove()} onCancel={() => setConfirming(false)} />
      )}
    </div>
  )
}
