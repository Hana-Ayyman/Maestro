import type { User } from '../types'

/** The Phase 1 profile cards (Figure 2), colours from the mockups. IDs match bluetooth/users.json. */
export const USERS: User[] = [
  { id: 'U1', name: 'Adel', color: '#7C5CFF', card: 1, bleName: 'MAESTRO-U1', gender: 'male', ageBand: 'adult' },
  { id: 'U2', name: 'Hana', color: '#FF6FB5', card: 2, bleName: 'MAESTRO-U2', gender: 'female', ageBand: 'adult' },
  { id: 'U3', name: 'Mazen', color: '#00C2A8', card: 3, bleName: 'MAESTRO-U3', gender: 'male', ageBand: 'adult' },
  { id: 'U4', name: 'Marwan', color: '#FFB547', card: 4, bleName: 'MAESTRO-U4', gender: 'male', ageBand: 'adult' },
  { id: 'U5', name: 'Ahmed', color: '#5AC8FA', card: 5, bleName: 'MAESTRO-U5', gender: 'male', ageBand: 'adult' },
]

export const GUEST: User = { id: 'guest', name: 'Guest', color: '#3A3D4C', card: null, bleName: null, gender: null, ageBand: null }
