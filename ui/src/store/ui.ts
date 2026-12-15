import { create } from 'zustand'
import { TIMING } from '../config/context'

export interface Toast {
  id: number
  emoji: string
  text: string
  small?: string
  /** When set, the toast is an undo toast: "back" (fist / Z) while it shows runs this (Phase 1 §1.7). */
  undo?: () => void
  /** ms timestamp when it disappears. */
  until: number
  ms: number
}

/** A destructive change the context proposes (R13-D); the user confirms with 👍 or keeps with ✊. */
export interface ContextConfirm { op: 'remove_song'; playlist_id: string; song_id: string; text: string; userId: string }

interface UiStore {
  toast: Toast | null
  contextConfirm: ContextConfirm | null
  /** Volume panel (Figure 4) visible until this time. */
  volumeHudUntil: number
  showToast: (t: { emoji: string; text: string; small?: string; undo?: () => void; ms?: number }) => void
  clearToast: (id?: number) => void
  showVolumeHud: () => void
  /** True while an undo toast is on screen. */
  undoOpen: () => boolean
  /** Runs the visible undo, if any. Returns whether it did. */
  runUndo: () => boolean
}

let nextId = 1

/**
 * Things "back" (fist / Z) closes before it leaves the screen: dialogs, the keyboard's
 * naming step. Last opened, first closed. Overlays that are routes (Add to playlist,
 * Help) close through history instead.
 */
const backHandlers: (() => void)[] = []

export function pushBackHandler(handler: () => void): () => void {
  backHandlers.push(handler)
  return () => {
    const i = backHandlers.lastIndexOf(handler)
    if (i >= 0) backHandlers.splice(i, 1)
  }
}

export function runBackHandler(): boolean {
  const handler = backHandlers[backHandlers.length - 1]
  if (!handler) return false
  handler()
  return true
}

export const useUi = create<UiStore>((set, get) => ({
  toast: null,
  contextConfirm: null,
  volumeHudUntil: 0,
  showToast: ({ ms, ...t }) => {
    const duration = ms ?? (t.undo ? TIMING.undoMs : TIMING.toastMs)
    const toast: Toast = { ...t, id: nextId++, ms: duration, until: Date.now() + duration }
    set({ toast })
    setTimeout(() => get().clearToast(toast.id), duration)
  },
  clearToast: id => set(s => (id === undefined || s.toast?.id === id ? { toast: null } : s)),
  showVolumeHud: () => set({ volumeHudUntil: Date.now() + TIMING.volumeHudMs }),
  undoOpen: () => {
    const t = get().toast
    return !!t?.undo && Date.now() < t.until
  },
  runUndo: () => {
    const t = get().toast
    if (!t?.undo || Date.now() >= t.until) return false
    set({ toast: null })
    t.undo()
    return true
  },
}))
