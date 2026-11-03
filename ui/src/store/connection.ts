import { create } from 'zustand'

/** off = disabled (?bridge=off) · connecting · open = bridge reached · closed = bridge not running (retrying). */
export type BridgeState = 'off' | 'connecting' | 'open' | 'closed'

interface ConnectionStore {
  bridge: BridgeState
  /** The bridge reaches the team server at 127.0.0.1:65434. */
  server: boolean
  /** A load_content arrived from the server, so the real context module (or a stand-in) is live
   *  and the in-browser mock context switches off. */
  contextLive: boolean
  set: (patch: Partial<Omit<ConnectionStore, 'set'>>) => void
}

export const useConnection = create<ConnectionStore>(set => ({
  bridge: 'connecting',
  server: false,
  contextLive: false,
  set: patch => set(patch),
}))
