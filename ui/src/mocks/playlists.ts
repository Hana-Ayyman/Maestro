import type { Playlist, UserId } from '../types'
import { SONGS } from './songs'
import { USERS } from './users'

/** Art index per playlist name, as in the mockups' Library (Figure 6). */
const ART: Record<string, number> = {
  Favorites: 0, Chill: 1, Workout: 2, 'Study Focus': 3, 'Road Trip': 4, 'Arabic Classics': 5,
  'Rainy Days': 6, Throwbacks: 7, 'Late Night': 8, 'Daily Mix 1': 5,
}

export const slug = (name: string) => name.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/(^-|-$)/g, '')

function playlist(ownerId: UserId, name: string, songs: number[], art = ART[name] ?? 9): Playlist {
  return {
    id: `${ownerId}-${slug(name)}`, name, ownerId, art,
    songIds: songs.map(n => `s${n}`),
    kind: name === 'Favorites' ? 'favorites' : 'normal',
  }
}

/** Hana's library exactly as the mockups show it. Chill starts with the Figure 7 rows. */
const HANA: Array<[string, number[]]> = [
  ['Favorites', [2, 9, 6, 16, 28, 12]],
  ['Chill', [3, 1, 4, 7, 10, 8, 12, 16, 25, 20]],
  ['Workout', [13, 19, 24, 5, 11, 27]],
  ['Study Focus', [14, 21, 29, 8, 20, 2]],
  ['Road Trip', [30, 11, 5, 17, 28, 9]],
  ['Arabic Classics', [15, 22, 26]],
  ['Rainy Days', [16, 25, 7, 3]],
  ['Throwbacks', [17, 27, 9, 6]],
  ['Late Night', [18, 23, 1, 28, 10]],
  ['Daily Mix 1', [6, 7, 8, 9, 10, 11]],
]

/** Every user has the four time-of-day playlists (context rule R8) plus a few of their own. */
const OTHERS: Record<string, string[]> = {
  U1: ['Favorites', 'Chill', 'Workout', 'Study Focus', 'Late Night', 'Road Trip', 'Daily Mix 1'],
  U3: ['Favorites', 'Chill', 'Workout', 'Study Focus', 'Late Night', 'Throwbacks', 'Daily Mix 1'],
  U4: ['Favorites', 'Chill', 'Workout', 'Study Focus', 'Late Night', 'Rainy Days', 'Daily Mix 1'],
  U5: ['Favorites', 'Chill', 'Workout', 'Study Focus', 'Late Night', 'Arabic Classics', 'Daily Mix 1'],
}

/** Deterministic pick of `count` distinct songs, so every reload shows the same library. */
function pick(seed: string, count: number): number[] {
  let h = 2166136261
  for (const c of seed) h = Math.imul(h ^ c.charCodeAt(0), 16777619)
  const pool = SONGS.map((_, i) => i + 1)
  const out: number[] = []
  while (out.length < count) {
    h = Math.imul(h ^ (h >>> 15), 2246822507) >>> 0
    out.push(pool.splice(h % pool.length, 1)[0])
  }
  return out
}

export function initialPlaylists(): Playlist[] {
  const all = HANA.map(([name, songs]) => playlist('U2', name, songs))
  for (const user of USERS) {
    if (user.id === 'U2') continue
    for (const name of OTHERS[user.id]) all.push(playlist(user.id, name, pick(`${user.id}:${name}`, 6 + (name.length % 4))))
  }
  // Guest: a shared default set that is never saved to (Phase 1: "a Guest profile saves nothing").
  for (const name of ['Chill', 'Workout', 'Study Focus', 'Late Night', 'Road Trip', 'Daily Mix 1']) {
    all.push(playlist('guest', name, pick(`guest:${name}`, 8)))
  }
  return all
}

/** Recently played per user. Hana's is the mockups' Home row (Figure 3). */
export function initialRecent(): Record<UserId, string[]> {
  const recent: Record<UserId, string[]> = { U2: [3, 6, 7, 8, 9, 10].map(n => `s${n}`), guest: [] }
  for (const user of USERS) if (!recent[user.id]) recent[user.id] = pick(`${user.id}:recent`, 6).map(n => `s${n}`)
  return recent
}
