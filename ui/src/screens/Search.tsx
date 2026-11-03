/**
 * Screen 4: Search with the on-screen keyboard. Ported from the mockups' S.search (Figure 5).
 * Phase II: keys are chosen with the highlight + 👍 / ✓ (no dwell, no pinch backspace: ⌫ is a
 * key). "Speak instead" is gone (no voice in Phase II). Suggestions appear after 2 letters and
 * results update after every letter (Phase 1 §1.8). Each result has a ＋ cell that opens Add to
 * playlist (the mockups' ✌️ add).
 * States: 4a typing · 4b results · 4c loading · 4d no results.
 */
import { useNavigate } from 'react-router-dom'
import { create } from 'zustand'
import { Art, E } from '../components/Art'
import { EmptyState, RowSkeleton } from '../components/Feedback'
import { Keyboard, typeKey } from '../components/Keyboard'
import { useFocusable } from '../components/useFocusable'
import { useGestureEmoji } from '../components/useGestureEmoji'
import { SCREENS } from '../config/screens'
import { openOverlay } from '../input/controller'
import { useAsync } from '../lib/useAsync'
import * as api from '../services/api'
import { usePlayer } from '../store/player'
import type { Song } from '../types'

/** The query survives a trip to Now Playing and back. */
export const useSearchQuery = create<{ query: string; set: (q: string) => void }>(set => ({ query: '', set: query => set({ query }) }))

function Suggestion({ text }: { text: string }) {
  const setQuery = useSearchQuery(s => s.set)
  const { ref, focused, props } = useFocusable<HTMLSpanElement>(`search-suggest-${text}`, { onSelect: () => setQuery(text) })
  return <span ref={ref} {...props} className={`pill ${focused ? 'target' : ''}`}>↗ {text}</span>
}

function Result({ song, list, index }: { song: Song; list: Song[]; index: number }) {
  const navigate = useNavigate()
  const g = useGestureEmoji()
  const row = useFocusable(`search-result-${song.id}`, {
    meta: { song },
    onSelect: () => {
      usePlayer.getState().playQueue(list, index, 'Search')
      navigate(SCREENS.now_playing.route)
    },
  })
  const add = useFocusable<HTMLSpanElement>(`search-add-${song.id}`, {
    meta: { song },
    onSelect: () => openOverlay(navigate, `${SCREENS.add_to_playlist.route}/${song.id}`),
  })
  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
      <div ref={row.ref} {...row.props} className={row.focused ? 'target' : ''}
        style={{ flex: 1, display: 'flex', alignItems: 'center', gap: 12, padding: 8, borderRadius: 10, background: row.focused ? 'var(--panel2)' : undefined }}>
        <Art i={song.art} size={46} radius={6} />
        <div><div style={{ fontWeight: 700, fontSize: 14 }}>{song.title}</div><div style={{ color: 'var(--muted)', fontSize: 12 }}>Song · {song.artist}</div></div>
        {row.focused && <span className="pill" style={{ marginLeft: 'auto' }}><E>{g('yes')}</E> play</span>}
      </div>
      <span ref={add.ref} {...add.props} className={`pill ${add.focused ? 'target' : ''}`} style={{ padding: '8px 12px' }}>＋ add</span>
    </div>
  )
}

export function Search() {
  const g = useGestureEmoji()
  const { query, set } = useSearchQuery()
  const q = query.trim()
  const suggestions = useAsync(() => api.suggest(q), [q])
  const results = useAsync(() => api.searchSongs(q), [q])

  return (
    <>
      <h1>Search</h1>
      <div style={{ display: 'flex', gap: 12, marginTop: 18, width: 860 }}>
        <div style={{ flex: 1, height: 58, borderRadius: 14, background: 'var(--panel2)', border: '2px solid var(--accent)', display: 'flex', alignItems: 'center', padding: '0 18px', fontSize: 20, fontWeight: 650 }}>
          <E>🔍</E>&nbsp; {query}
          <span style={{ display: 'inline-block', width: 2, height: 24, background: 'var(--accent2)', marginLeft: 2 }} />
          <span style={{ marginLeft: 'auto', fontSize: 12, color: 'var(--muted)' }}>Keyboard · move the highlight, {g('yes')} per key</span>
        </div>
      </div>
      <div style={{ display: 'flex', gap: 28, marginTop: 50 }}>
        <div style={{ width: 640, background: 'var(--panel)', borderRadius: 18, padding: 16 }}>
          <Keyboard idPrefix="search" autoFocus onKey={k => set(typeKey(query, k))} />
          <div style={{ display: 'flex', gap: 6, marginTop: 12, flexWrap: 'wrap', minHeight: 26 }}>
            {q.length < 2
              ? <span style={{ color: 'var(--dim)', fontSize: 12.5 }}>Suggestions appear after 2 letters</span>
              : suggestions.data?.map(s => <Suggestion key={s} text={s} />)}
          </div>
        </div>
        <div style={{ flex: 1, maxWidth: 360 }}>
          <div style={{ fontWeight: 750, fontSize: 15, marginBottom: 10 }}>Top results</div>
          {!q ? (
            <div style={{ color: 'var(--muted)', fontSize: 14 }}>Type a song or artist. Results update after every letter.</div>
          ) : results.loading ? (
            <RowSkeleton rows={4} />
          ) : results.data?.length ? (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
              {results.data.slice(0, 6).map((s, i) => <Result key={s.id} song={s} list={results.data!} index={i} />)}
            </div>
          ) : (
            <EmptyState icon="🔎" title={`No songs match “${q}”`} hint={`Move to ⌫ and show ${g('yes')} to fix a letter, or ✕ clear to start again.`} />
          )}
        </div>
      </div>
    </>
  )
}
