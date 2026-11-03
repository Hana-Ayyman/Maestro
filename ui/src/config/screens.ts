/** load_content screens (agreement #2) ↔ routes. Numbers are the Phase 1 screens (§1.10). */
import type { Screen } from '../input/messages'

export const SCREENS: Record<Screen, { route: string; number: number; title: string }> = {
  users: { route: '/users', number: 1, title: "Who's listening?" },
  home: { route: '/home', number: 2, title: 'Home' },
  now_playing: { route: '/now-playing', number: 3, title: 'Now Playing' },
  search: { route: '/search', number: 4, title: 'Search' },
  library: { route: '/library', number: 5, title: 'Library' },
  playlist: { route: '/playlist', number: 6, title: 'Playlist view' },
  add_to_playlist: { route: '/add-to-playlist', number: 7, title: 'Add to playlist' },
  help: { route: '/help', number: 8, title: 'Gesture help' },
}

export function screenFromPath(pathname: string): Screen | null {
  const entry = (Object.entries(SCREENS) as [Screen, { route: string }][])
    .find(([, s]) => pathname === s.route || pathname.startsWith(s.route + '/'))
  return entry ? entry[0] : null
}
