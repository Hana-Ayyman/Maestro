/** Domain types shared by the service layer, stores and screens. */

/** 'U1'–'U5' (Phase 1 profile cards #1–#5, shared with bluetooth/users.json) or 'guest'. */
export type UserId = string

export interface User {
  id: UserId
  name: string
  color: string
  /** Phase 1 profile card number; null for Guest. */
  card: number | null
  /** Name the user's phone advertises over BLE, e.g. MAESTRO-U2. */
  bleName: string | null
  /** Phase IV: drives the theme accent (context-rules §8.3). Null for Guest until the face module estimates it. */
  gender?: 'female' | 'male' | null
  ageBand?: 'child' | 'adult' | 'senior' | null
}

export interface Song {
  id: string
  title: string
  artist: string
  album: string
  durationSec: number
  /** Index into the mockups' art palette (components/Art.tsx). */
  art: number
}

export interface Playlist {
  id: string
  name: string
  ownerId: UserId
  art: number
  songIds: string[]
  /** Favorites is a playlist too, but it can't be deleted or added to by hand. */
  kind: 'favorites' | 'normal'
}

export type TimeOfDay = 'morning' | 'afternoon' | 'evening' | 'night'

export interface HomeData {
  /** The six quick-pick tiles (Figure 3), with the time-of-day suggestion among them. */
  quickPicks: Playlist[]
  recentlyPlayed: Song[]
  playlists: Playlist[]
}

export interface PlaybackState {
  queue: Song[]
  index: number
  playing: boolean
  positionSec: number
  /** 0–100 */
  volume: number
  /** Where the queue came from, e.g. 'Chill' (shown as NOW PLAYING · FROM "CHILL"). */
  contextLabel: string | null
}
