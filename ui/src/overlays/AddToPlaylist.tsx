/**
 * Screen 7: Create / Add to playlist. Ported from the mockups' S.add (Figure 8): a modal over
 * the dimmed screen behind it, "Create new playlist" as the first (dashed) row, then the user's
 * playlists. Phase II: opened from a song's ＋ cell (✌️ is not in the Phase II vocabulary), rows
 * are chosen with the highlight + 👍 / ✓, the playlist name is typed on the on-screen keyboard
 * (the mockups' voice card is gone), and ✊ / Z cancels.
 * Lists exclude Favorites and playlists that already have the song.
 * States: 7a choosing · 7b naming a new playlist · 7c "Added to …" toast with undo.
 * /add-to-playlist/new (from Library's "New playlist" tile) opens straight into naming, with no song.
 */
import { useEffect, useState, type ReactNode } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { Art, E } from '../components/Art'
import { RowSkeleton } from '../components/Feedback'
import { Keyboard, typeKey } from '../components/Keyboard'
import { StagePortal } from '../components/StagePortal'
import { useFocusable } from '../components/useFocusable'
import { useGestureEmoji } from '../components/useGestureEmoji'
import { SCREENS } from '../config/screens'
import { useAsync } from '../lib/useAsync'
import { sound } from '../lib/sound'
import * as api from '../services/api'
import { useSession } from '../store/session'
import { pushBackHandler, useUi } from '../store/ui'
import type { Playlist } from '../types'
import { closeOverlay, useOverlayScope } from './useOverlayScope'

const SCOPE = 'modal'

function Choice({ id, children, onSelect, autoFocus, dashed }: { id: string; children: ReactNode; onSelect: () => void; autoFocus?: boolean; dashed?: boolean }) {
  const { ref, focused, props } = useFocusable(id, { scope: SCOPE, onSelect, autoFocus })
  return (
    <div ref={ref} {...props} className={focused ? 'target' : ''} style={{
      display: 'flex', alignItems: 'center', gap: 14, padding: dashed ? 12 : '10px 12px', borderRadius: 12,
      ...(dashed ? { border: '2px dashed var(--accent)', background: 'rgba(124,92,255,.08)' } : { background: 'var(--panel2)' }),
    }}>{children}</div>
  )
}

export function AddToPlaylist() {
  const { songId = 'new' } = useParams()
  const navigate = useNavigate()
  const g = useGestureEmoji()
  const userId = useSession(s => s.activeUserId) ?? 'guest'
  const createOnly = songId === 'new'
  const [naming, setNaming] = useState(createOnly)
  const [name, setName] = useState('')
  const { data, loading } = useAsync(
    () => Promise.all([createOnly ? Promise.resolve(null) : api.getSong(songId), api.getPlaylists(userId)]),
    [songId, userId],
  )
  const [song, playlists] = data ?? [null, [] as Playlist[]]
  const choices = playlists.filter(p => p.kind === 'normal' && !(song && p.songIds.includes(song.id)))
  const toast = useUi.getState().showToast
  const close = () => closeOverlay(navigate, createOnly ? SCREENS.library.route : SCREENS.home.route)
  useOverlayScope(SCOPE)

  // ✊ while naming goes back to the list (unless the overlay was opened just to create).
  useEffect(() => (naming && !createOnly ? pushBackHandler(() => setNaming(false)) : undefined), [naming, createOnly])

  const add = async (p: Playlist) => {
    if (!song) return
    const added = await api.addSongToPlaylist(userId, p.id, song.id)
    if (added) {
      sound.chime()
      toast({ emoji: '✅', text: `Added to ${p.name}`, small: '✊ Undo · 3s', undo: () => void api.removeSongFromPlaylist(userId, p.id, song.id) })
    } else toast({ emoji: 'ℹ️', text: `Already in ${p.name}` })
    close()
  }

  const create = async () => {
    const clean = name.trim().replace(/\b\w/g, c => c.toUpperCase())
    if (!clean) return toast({ emoji: '⌨️', text: 'Type a name first' })
    const p = await api.createPlaylist(userId, clean, playlists.length % 10)
    if (!p) return toast({ emoji: '👤', text: 'Guest saves nothing', small: 'Pick your profile to make playlists' })
    if (song) await api.addSongToPlaylist(userId, p.id, song.id)
    sound.chime()
    toast({
      emoji: '✅', text: song ? `Created “${p.name}” and added ${song.title}` : `Created “${p.name}”`, small: '✊ Undo · 3s',
      undo: () => void api.deletePlaylist(userId, p.id),
    })
    close()
  }

  return (
    <StagePortal>
      <div className="dim" />
      <div className="modal" style={{ left: 420, top: naming ? 70 : 110, width: 600, padding: 26 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 14 }}>
          {song ? <Art i={song.art} size={64} radius={8} /> : <div style={{ width: 64, height: 64, borderRadius: 8, background: 'var(--panel2)', display: 'grid', placeItems: 'center', fontSize: 30, color: 'var(--accent2)' }}>+</div>}
          <div>
            <div style={{ fontSize: 12, color: 'var(--accent2)', fontWeight: 800, letterSpacing: 1.2 }}>{naming ? 'CREATE PLAYLIST' : '＋ ADD TO PLAYLIST'}</div>
            <div style={{ fontSize: 22, fontWeight: 800, marginTop: 4 }}>
              {song ? <>{song.title} <span style={{ color: 'var(--muted)', fontWeight: 500, fontSize: 16 }}>· {song.artist}</span></> : 'New playlist'}
            </div>
          </div>
        </div>

        {userId === 'guest' ? (
          <div style={{ marginTop: 20, color: 'var(--muted)' }}>Guest saves nothing. Choose your profile on “Who’s listening?” to keep playlists.</div>
        ) : naming ? (
          <div style={{ marginTop: 18 }}>
            <div style={{ height: 52, borderRadius: 12, background: 'var(--panel2)', border: '2px solid var(--accent)', display: 'flex', alignItems: 'center', padding: '0 16px', fontSize: 19, fontWeight: 650 }}>
              {name || <span style={{ color: 'var(--dim)' }}>Playlist name</span>}
              <span style={{ display: 'inline-block', width: 2, height: 22, background: 'var(--accent2)', marginLeft: 2 }} />
            </div>
            <div style={{ marginTop: 14 }}><Keyboard idPrefix="name" scope={SCOPE} autoFocus onKey={k => setName(v => typeKey(v, k).slice(0, 28))} /></div>
            <div style={{ marginTop: 12 }}>
              <Choice id="create-confirm" onSelect={() => void create()}>
                <E style={{ fontSize: 22 }}>{g('yes')}</E><b>Create “{name.trim() || '…'}”{song ? ` and add ${song.title}` : ''}</b>
              </Choice>
            </div>
          </div>
        ) : (
          <div style={{ marginTop: 20, display: 'flex', flexDirection: 'column', gap: 8, maxHeight: 470, overflowY: 'auto', scrollbarWidth: 'none' }}>
            <Choice id="add-create" dashed autoFocus onSelect={() => setNaming(true)}>
              <div style={{ width: 48, height: 48, borderRadius: 8, background: 'var(--panel2)', display: 'grid', placeItems: 'center', fontSize: 26, color: 'var(--accent2)' }}>+</div>
              <div><div style={{ fontWeight: 750 }}>Create new playlist</div><div style={{ color: 'var(--muted)', fontSize: 12.5 }}>Name it with the on-screen keyboard</div></div>
            </Choice>
            {loading && !data ? <RowSkeleton rows={4} /> : choices.map(p => (
              <Choice key={p.id} id={`add-${p.id}`} onSelect={() => void add(p)}>
                <Art i={p.art} size={48} radius={8} />
                <div><div style={{ fontWeight: 700 }}>{p.name}</div><div style={{ color: 'var(--muted)', fontSize: 12.5 }}>{p.songIds.length} songs</div></div>
              </Choice>
            ))}
          </div>
        )}

        <div style={{ display: 'flex', justifyContent: 'space-between', marginTop: 18, color: 'var(--muted)', fontSize: 13, fontWeight: 600 }}>
          <span><E>{g('up') + g('down')}</E> Move · <E>{g('yes')}</E> {naming ? 'type / create' : 'choose'}</span>
          <span><E>{g('back')}</E> {naming && !createOnly ? 'back to the list' : 'cancel'}</span>
        </div>
      </div>
    </StagePortal>
  )
}
