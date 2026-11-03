import type { Playlist, UserId } from '../types'
import { initialPlaylists, initialRecent } from './playlists'

/** In-memory "backend" behind services/api.ts. Resets on page reload. */
export const db = {
  playlists: initialPlaylists() as Playlist[],
  recent: initialRecent() as Record<UserId, string[]>,
  /** Users who have signed in on this device before (context rule: help opens on first visit). */
  visited: new Set<UserId>(['U2']),
}
