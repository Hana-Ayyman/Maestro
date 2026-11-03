import { create } from 'zustand'

/**
 * Bumped by services/api.ts after every write (favourite, add, create, delete, restore),
 * so screens showing that data reload it: e.g. undoing a delete brings the playlist back
 * in the Library at once.
 */
export const useDataVersion = create<{ version: number }>(() => ({ version: 0 }))

export const bumpDataVersion = () => useDataVersion.setState(s => ({ version: s.version + 1 }))
