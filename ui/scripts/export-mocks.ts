/**
 * Prints the UI's mock data as JSON, so backend/seed.json starts from exactly the
 * same users, songs and playlists the app shows without a backend.
 *   node <esbuild> ui/scripts/export-mocks.ts --bundle --platform=node | node > backend/seed.json
 */
import { initialPlaylists, initialRecent } from '../src/mocks/playlists'
import { SONGS } from '../src/mocks/songs'
import { GUEST, USERS } from '../src/mocks/users'

console.log(JSON.stringify({ users: USERS, guest: GUEST, songs: SONGS, playlists: initialPlaylists(), recent: initialRecent() }, null, 1))
