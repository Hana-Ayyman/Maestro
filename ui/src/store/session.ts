import { create } from 'zustand'
import type { GestureName, Mode } from '../config/gestures'
import type { Screen } from '../input/messages'
import type { AgeBand, Emotion, Gender } from '../config/themes'
import type { UserId } from '../types'

export interface LastGesture {
  name: GestureName
  mode: Mode
  at: number
}

/** Who is listening and what the context is. Written by input/controller.ts from messages. */
interface SessionStore {
  activeUserId: UserId | null
  mode: Mode
  /** Someone is in front of the camera (presence_changed). */
  present: boolean
  /** Registered phones in range (user_discovered / user_lost), with signal strength when known. */
  nearby: Record<UserId, number | null>
  lastGesture: LastGesture | null
  currentScreen: Screen | null
  /** R8: set with Home content. */
  greeting: string | null
  suggested: string | null
  /** R7: 'away' dims the UI. */
  overlay: 'away' | null
  /** R3: someone else's phone arrived; "👍 to switch" prompt. */
  newcomer: UserId | null
  // Phase IV camera context (feedback on the tracking card; the theme itself comes in load_content)
  /** face_identified: who the camera sees ('unknown' for a guest), with estimated gender / age for guests. */
  face: { userId: string; gender: Gender | null; ageBand: AgeBand | null; estimated: boolean } | null
  emotion: Emotion | null
  /** Objects in view by YOLO track id. */
  objects: Record<number, string>
  /** R10b: identity confirmed by face and / or phone. */
  identity: { face: boolean; phone: boolean } | null
  set: (patch: Partial<Omit<SessionStore, 'set'>>) => void
}

export const useSession = create<SessionStore>(set => ({
  activeUserId: null,
  mode: 'hand',
  present: true,
  nearby: {},
  lastGesture: null,
  currentScreen: null,
  greeting: null,
  suggested: null,
  overlay: null,
  newcomer: null,
  face: null,
  emotion: null,
  objects: {},
  identity: null,
  set: patch => set(patch),
}))
