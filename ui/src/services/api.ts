/**
 * Service layer. Every data operation the UI needs, as an async function over
 * the in-memory mocks (src/mocks). The JSDoc on each names the REST endpoint a
 * real backend would expose, so it can be swapped in without touching screens.
 *
 * Guest saves nothing (Phase 1): writes for 'guest' resolve without changing data.
 */
import { db } from '../mocks/db'
import { remote } from './http'
import { slug } from '../mocks/playlists'
import { SONGS } from '../mocks/songs'
import { GUEST, USERS } from '../mocks/users'
import { bumpDataVersion } from '../store/dataVersion'
import type { HomeData, Playlist, Song, User, UserId } from '../types'

let latencyMs = 120
const wait = () => new Promise(r => setTimeout(r, latencyMs))

/** Simulated network delay. The gallery raises it to freeze the loading states (#4c, #22). */
export function setLatency(ms: number) {
  latencyMs = ms
}
const clone = <T,>(x: T): T => structuredClone(x)
const songsOf = (ids: string[]) => ids.map(id => SONGS.find(s => s.id === id)).filter((s): s is Song => !!s)
const owned = (userId: UserId) => db.playlists.filter(p => p.ownerId === userId)
const favoritesOf = (userId: UserId) => owned(userId).find(p => p.kind === 'favorites')

/** GET /users — the profiles on "Who's listening?", without Guest. */
export async function getUsers(): Promise<User[]> {
  const r = await remote<User[]>('GET', '/users'); if (r !== undefined) return r
  await wait()
  return clone(USERS)
}

/** GET /users/:id — also resolves 'guest'. */
export async function getUser(userId: UserId): Promise<User | null> {
  const r = await remote<User | null>('GET', `/users/${userId}`); if (r !== undefined) return r
  await wait()
  return clone(userId === 'guest' ? GUEST : USERS.find(u => u.id === userId) ?? null)
}

/** GET /songs/:id */
export async function getSong(songId: string): Promise<Song | null> {
  const r = await remote<Song | null>('GET', `/songs/${songId}`); if (r !== undefined) return r
  await wait()
  return clone(SONGS.find(s => s.id === songId) ?? null)
}

/**
 * GET /users/:id/home?suggested=:playlistName
 * The six quick picks keep the mockups' order (Favorites, Chill, Workout, Study Focus,
 * Road Trip, Daily Mix 1). The time-of-day suggestion (context rule R8) replaces the
 * last tile when it is not already one of them.
 */
export async function getHome(userId: UserId, suggested: string | null): Promise<HomeData> {
  const r = await remote<HomeData>('GET', `/users/${userId}/home${suggested ? `?suggested=${encodeURIComponent(suggested)}` : ''}`); if (r !== undefined) return r
  await wait()
  const mine = owned(userId)
  const order = ['Favorites', 'Chill', 'Workout', 'Study Focus', 'Road Trip', 'Daily Mix 1']
  let picks = order.map(n => mine.find(p => p.name === n)).filter((p): p is Playlist => !!p)
  for (const p of mine) if (picks.length < 6 && !picks.includes(p)) picks.push(p)
  picks = picks.slice(0, 6)
  const suggestion = suggested ? mine.find(p => p.name === suggested) : undefined
  if (suggestion && !picks.includes(suggestion)) picks[picks.length - 1] = suggestion
  return clone({ quickPicks: picks, recentlyPlayed: songsOf(db.recent[userId] ?? []), playlists: mine.filter(p => p.kind === 'normal') })
}

/** GET /users/:id/playlists — Favorites first, then the user's playlists in library order. */
export async function getPlaylists(userId: UserId): Promise<Playlist[]> {
  const r = await remote<Playlist[]>('GET', `/users/${userId}/playlists`); if (r !== undefined) return r
  await wait()
  return clone(owned(userId))
}

/** GET /users/:id/playlists/:playlistId — the playlist and its songs, in order. */
export async function getPlaylist(userId: UserId, playlistId: string): Promise<{ playlist: Playlist; songs: Song[] } | null> {
  const r = await remote<{ playlist: Playlist; songs: Song[] } | null>('GET', `/users/${userId}/playlists/${playlistId}`); if (r !== undefined) return r
  await wait()
  const playlist = owned(userId).find(p => p.id === playlistId)
  return playlist ? clone({ playlist, songs: songsOf(playlist.songIds) }) : null
}

/** GET /users/:id/playlists?name=:name — used when the context module names a playlist ("Chill"). */
export async function findPlaylistByName(userId: UserId, name: string): Promise<Playlist | null> {
  const r = await remote<Playlist[]>('GET', `/users/${userId}/playlists?name=${encodeURIComponent(name)}`); if (r !== undefined) return r[0] ?? null
  await wait()
  return clone(owned(userId).find(p => p.name.toLowerCase() === name.toLowerCase() || p.id === name) ?? null)
}

/** GET /users/:id/favorites — the ids, for hearts on rows and the player. */
export async function getFavoriteIds(userId: UserId): Promise<string[]> {
  const r = await remote<string[]>('GET', `/users/${userId}/favorites`); if (r !== undefined) return r
  await wait()
  return [...(favoritesOf(userId)?.songIds ?? [])]
}

/** PUT /users/:id/favorites/:songId (liked) · DELETE /users/:id/favorites/:songId (unliked). Returns the new state. */
export async function setFavorite(userId: UserId, songId: string, liked: boolean): Promise<boolean> {
  if (userId !== 'guest') { const r = await remote<{ liked: boolean }>('PUT', `/users/${userId}/favorites/${songId}`, { on: liked }); if (r !== undefined) { bumpDataVersion(); return r.liked } }
  await wait()
  const fav = favoritesOf(userId)
  if (!fav || userId === 'guest') return false
  fav.songIds = fav.songIds.filter(id => id !== songId)
  if (liked) fav.songIds.unshift(songId)
  bumpDataVersion()
  return liked
}

/** POST /users/:id/playlists {name, art} */
export async function createPlaylist(userId: UserId, name: string, art: number): Promise<Playlist | null> {
  if (userId !== 'guest') { const r = await remote<Playlist>('POST', `/users/${userId}/playlists`, { name, art }); if (r !== undefined) { bumpDataVersion(); return r } }
  await wait()
  if (userId === 'guest') return null
  let id = `${userId}-${slug(name) || 'playlist'}`
  while (db.playlists.some(p => p.id === id)) id += '-2'
  const playlist: Playlist = { id, name, ownerId: userId, art, songIds: [], kind: 'normal' }
  db.playlists.push(playlist)
  bumpDataVersion()
  return clone(playlist)
}

/** DELETE /users/:id/playlists/:playlistId — returns what was deleted, so it can be restored (undo). */
export async function deletePlaylist(userId: UserId, playlistId: string): Promise<{ playlist: Playlist; index: number } | null> {
  if (userId !== 'guest') { const r = await remote<{ playlist: Playlist; index: number }>('DELETE', `/users/${userId}/playlists/${playlistId}`); if (r !== undefined) { bumpDataVersion(); return r } }
  await wait()
  const index = db.playlists.findIndex(p => p.id === playlistId && p.ownerId === userId && p.kind === 'normal')
  if (index < 0 || userId === 'guest') return null
  const [playlist] = db.playlists.splice(index, 1)
  bumpDataVersion()
  return clone({ playlist, index })
}

/** POST /users/:id/playlists/:playlistId/restore — undo of deletePlaylist. */
export async function restorePlaylist(deleted: { playlist: Playlist; index: number }): Promise<void> {
  const r = await remote('POST', `/users/${deleted.playlist.ownerId}/playlists/${deleted.playlist.id}/restore`, deleted); if (r !== undefined) { bumpDataVersion(); return }
  await wait()
  if (!db.playlists.some(p => p.id === deleted.playlist.id)) db.playlists.splice(deleted.index, 0, clone(deleted.playlist))
  bumpDataVersion()
}

/** POST /users/:id/playlists/:playlistId/songs {songId} — returns false if it was already there. */
export async function addSongToPlaylist(userId: UserId, playlistId: string, songId: string): Promise<boolean> {
  if (userId !== 'guest') { const r = await remote<{ added: boolean }>('POST', `/users/${userId}/playlists/${playlistId}/songs/${songId}`); if (r !== undefined) { bumpDataVersion(); return r.added } }
  await wait()
  const playlist = owned(userId).find(p => p.id === playlistId)
  if (!playlist || userId === 'guest' || playlist.songIds.includes(songId)) return false
  playlist.songIds.push(songId)
  bumpDataVersion()
  return true
}

/** DELETE /users/:id/playlists/:playlistId/songs/:songId — also the undo of addSongToPlaylist. */
export async function removeSongFromPlaylist(userId: UserId, playlistId: string, songId: string): Promise<void> {
  { const r = await remote('DELETE', `/users/${userId}/playlists/${playlistId}/songs/${songId}`); if (r !== undefined) { bumpDataVersion(); return } }
  await wait()
  const playlist = owned(userId).find(p => p.id === playlistId)
  if (playlist) playlist.songIds = playlist.songIds.filter(id => id !== songId)
  bumpDataVersion()
}

/** GET /users/:id/recent */
export async function getRecentlyPlayed(userId: UserId): Promise<Song[]> {
  const r = await remote<Song[]>('GET', `/users/${userId}/recent`); if (r !== undefined) return r
  await wait()
  return clone(songsOf(db.recent[userId] ?? []))
}

/** GET /songs?q=:query — title or artist contains the query. */
export async function searchSongs(query: string): Promise<Song[]> {
  if (query.trim()) { const r = await remote<Song[]>('GET', `/songs?q=${encodeURIComponent(query.trim())}`); if (r !== undefined) return r }
  await wait()
  const q = query.trim().toLowerCase()
  if (!q) return []
  return clone(SONGS.filter(s => s.title.toLowerCase().includes(q) || s.artist.toLowerCase().includes(q)))
}

/** GET /songs/suggest?q=:prefix — suggestions after 2 letters (Phase 1 §1.8). */
export async function suggest(prefix: string): Promise<string[]> {
  const r = await remote<string[]>('GET', `/songs/suggest?q=${encodeURIComponent(prefix)}`); if (r !== undefined) return r
  await wait()
  const q = prefix.trim().toLowerCase()
  if (q.length < 2) return []
  const words = SONGS.flatMap(s => [s.title, s.artist]).map(w => w.toLowerCase())
  return [...new Set(words.filter(w => w.startsWith(q) || w.split(' ').some(part => part.startsWith(q))))].slice(0, 3)
}

/** GET /users/:id/visited — false the first time a user signs in on this device (help opens). */
export async function hasVisited(userId: UserId): Promise<boolean> {
  const r = await remote<{ visited: boolean }>('GET', `/users/${userId}/visited`); if (r !== undefined) return r.visited
  await wait()
  const seen = db.visited.has(userId)
  db.visited.add(userId)
  return seen
}

// Playback. The mock player is a silent timer in store/player.ts; these record
// the commands the way a real playback service would receive them.

/** POST /users/:id/playback/play {songId, context} — also adds the song to recently played. */
export async function play(userId: UserId, songId: string, _context: string | null): Promise<void> {
  if (userId !== 'guest') { const r = await remote('POST', `/users/${userId}/recent/${songId}`); if (r !== undefined) return }
  await wait()
  if (userId === 'guest') return
  db.recent[userId] = [songId, ...(db.recent[userId] ?? []).filter(id => id !== songId)].slice(0, 12)
}

/** POST /users/:id/playback/pause */
export async function pause(_userId: UserId): Promise<void> {
  await wait()
}

/** POST /users/:id/playback/next */
export async function next(_userId: UserId): Promise<void> {
  await wait()
}

/** POST /users/:id/playback/previous */
export async function prev(_userId: UserId): Promise<void> {
  await wait()
}

/** PUT /users/:id/playback/volume {volume} — 0–100 */
export async function setVolume(_userId: UserId, _volume: number): Promise<void> {
  await wait()
}

// ---- Phase IV: context-driven CRUD (context-rules §8.2) --------------------------------

/** PATCH /users/:id/playlists/:playlistId {name} — rename (Update). Returns the old name, for undo. */
export async function renamePlaylist(userId: UserId, playlistId: string, name: string): Promise<string | null> {
  if (userId !== 'guest' && name.trim()) { const before = await remote<{ playlist: Playlist } | null>('GET', `/users/${userId}/playlists/${playlistId}`); if (before !== undefined) { if (!before || before.playlist.kind === 'favorites') return null; await remote('PATCH', `/users/${userId}/playlists/${playlistId}`, { name: name.trim() }); bumpDataVersion(); return before.playlist.name } }
  await wait()
  const playlist = owned(userId).find(p => p.id === playlistId)
  const clean = name.trim()
  if (!playlist || !clean || userId === 'guest' || playlist.kind === 'favorites') return null
  const old = playlist.name
  playlist.name = clean
  bumpDataVersion()
  return old
}

/** PATCH /users/:id/playlists/:playlistId {songIds} — replace the songs (R8-U refills the time mix). */
export async function setPlaylistSongs(userId: UserId, playlistId: string, songIds: string[]): Promise<void> {
  if (userId !== 'guest') { const r = await remote('PATCH', `/users/${userId}/playlists/${playlistId}`, { songIds }); if (r !== undefined) { bumpDataVersion(); return } }
  await wait()
  const playlist = owned(userId).find(p => p.id === playlistId)
  if (playlist && userId !== 'guest') playlist.songIds = [...songIds]
  bumpDataVersion()
}

/**
 * GET /songs?mood=:mood — songs of a mood. Moods come from Hana's library in the mockups:
 * Workout = energetic, Study Focus = focus, Late Night = dark, Chill = calm, the rest upbeat
 * (backend/seed.py uses the same rule).
 */
export async function songsByMood(mood: string, limit = 8): Promise<string[]> {
  const r = await remote<Song[]>('GET', `/songs?mood=${mood}&limit=${limit}`); if (r !== undefined) return r.map(s => s.id)
  await wait()
  return SONGS.filter(s => moodOf(s.id) === mood).slice(0, limit).map(s => s.id)
}

export function moodOf(songId: string): string {
  const hana = (name: string) => db.playlists.find(p => p.ownerId === 'U2' && p.name === name)?.songIds ?? []
  for (const [name, mood] of [['Workout', 'energetic'], ['Study Focus', 'focus'], ['Late Night', 'dark'], ['Chill', 'calm']] as const) {
    if (hana(name).includes(songId)) return mood
  }
  return 'upbeat'
}

/** DELETE /users/guest/data — R11b: a guest's session data is deleted when they leave (Delete). */
export async function wipeGuest(): Promise<void> {
  { const r = await remote('DELETE', '/users/guest/data'); if (r !== undefined) { bumpDataVersion(); return } }
  await wait()
  db.playlists = db.playlists.filter(p => p.ownerId !== 'guest')
  db.recent.guest = []
  bumpDataVersion()
}
