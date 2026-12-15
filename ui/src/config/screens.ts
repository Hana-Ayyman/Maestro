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

/** The Set up screen (face enrollment, gaze calibration, heatmap, experiment). */
export const SETUP_ROUTE = '/setup'

export function screenFromPath(pathname: string): Screen | null {
  // Set up and gaze calibration are not in the agreed screen list. To the context module they
  // are the Help screen: gestures move the highlight, and a load_content sent meanwhile
  // (a mood, the time of day) does not navigate away from them.
  if (pathname === SETUP_ROUTE || pathname === '/calibrate') return 'help'
  const entry = (Object.entries(SCREENS) as [Screen, { route: string }][])
    .find(([, s]) => pathname === s.route || pathname.startsWith(s.route + '/'))
  return entry ? entry[0] : null
}
