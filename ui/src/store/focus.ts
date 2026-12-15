/**
 * The highlight: Phase II's replacement for Phase 1's hand cursor.
 * Focusable elements register here; focus_up/down/left/right move the highlight to the
 * nearest element in that direction (spatial navigation over on-screen rectangles), and
 * select runs the highlighted element's action.
 *
 * Scopes: a modal pushes its own scope, so the highlight cannot leave it until it closes.
 */
import { create } from 'zustand'

export type Direction = 'up' | 'down' | 'left' | 'right'

interface Entry {
  id: string
  el: HTMLElement
  scope: string
  onSelect?: () => void
  /** Extra data for actions on the highlighted item (e.g. the song a row stands for). */
  meta?: Record<string, unknown>
}

const entries = new Map<string, Entry>()

interface FocusStore {
  focusedId: string | null
  scopes: string[]
  setFocus: (id: string | null) => void
  move: (dir: Direction) => boolean
  select: () => boolean
  pushScope: (scope: string) => void
  popScope: (scope: string) => void
  focusedMeta: () => Record<string, unknown> | undefined
}

const topScope = () => {
  const s = useFocus.getState().scopes
  return s[s.length - 1]
}
const inScope = () => [...entries.values()].filter(e => e.scope === topScope() && e.el.isConnected)
const center = (r: DOMRect) => ({ x: r.left + r.width / 2, y: r.top + r.height / 2 })

const inSidebar = (e: Entry) => !!e.el.closest('.side')

/**
 * Best candidate in a direction, like a TV remote:
 *  ↑ / ↓ stay in their column (the sidebar or the screen);
 *  ← / → stay on the same line, and only when nothing is left on that line do they cross
 *  between the screen and the sidebar (context-rules §2.5: "from the first one, the
 *  highlight moves into the sidebar").
 */
function nearest(from: Entry, dir: Direction, candidates: Entry[]): Entry | null {
  const a = from.el.getBoundingClientRect()
  if (dir === 'up' || dir === 'down') return closest(from, a, dir, candidates.filter(c => inSidebar(c) === inSidebar(from)))
  const sameLine = candidates.filter(c => {
    const b = c.el.getBoundingClientRect()
    return b.top < a.bottom - 4 && b.bottom > a.top + 4
  })
  return closest(from, a, dir, sameLine) ?? closest(from, a, dir, candidates.filter(c => inSidebar(c) !== inSidebar(from)))
}

function closest(from: Entry, a: DOMRect, dir: Direction, candidates: Entry[]): Entry | null {
  const ac = center(a)
  let best: Entry | null = null
  let bestScore = Infinity
  for (const c of candidates) {
    if (c === from) continue
    const b = c.el.getBoundingClientRect()
    const bc = center(b)
    let edgeGap: number, secondary: number
    if (dir === 'down') { edgeGap = b.top - a.bottom; secondary = Math.abs(bc.x - ac.x) }
    else if (dir === 'up') { edgeGap = a.top - b.bottom; secondary = Math.abs(bc.x - ac.x) }
    else if (dir === 'right') { edgeGap = b.left - a.right; secondary = Math.abs(bc.y - ac.y) }
    else { edgeGap = a.left - b.right; secondary = Math.abs(bc.y - ac.y) }
    // The candidate's centre must lie in that direction.
    const axisGap = dir === 'down' ? bc.y - ac.y : dir === 'up' ? ac.y - bc.y : dir === 'right' ? bc.x - ac.x : ac.x - bc.x
    if (axisGap <= 4) continue
    // Overlapping or nested elements (the ♥ / ＋ cells inside a song row) have no gap
    // between edges, so measure them centre to centre instead.
    const primary = edgeGap >= -8 ? Math.max(edgeGap, 0) : axisGap
    const score = primary + secondary * (dir === 'left' || dir === 'right' ? 3 : 1.5)
    if (score < bestScore) { bestScore = score; best = c }
  }
  return best
}

/** Top-left element of the scope, where the highlight starts when nothing is highlighted. */
function first(candidates: Entry[]): Entry | null {
  return candidates
    .map(e => ({ e, r: e.el.getBoundingClientRect() }))
    .sort((p, q) => p.r.top - q.r.top || p.r.left - q.r.left)[0]?.e ?? null
}

export const useFocus = create<FocusStore>((set, get) => ({
  focusedId: null,
  scopes: ['main'],

  setFocus: id => {
    set({ focusedId: id })
    if (id) entries.get(id)?.el.scrollIntoView({ block: 'nearest', inline: 'nearest' })
  },

  move: dir => {
    const candidates = inScope()
    const current = get().focusedId ? entries.get(get().focusedId!) : undefined
    const target = current && current.scope === topScope() && current.el.isConnected
      ? nearest(current, dir, candidates)
      : first(candidates)
    if (!target) return false
    get().setFocus(target.id)
    return true
  },

  select: () => {
    const e = get().focusedId ? entries.get(get().focusedId!) : undefined
    if (!e?.onSelect || e.scope !== topScope()) return false
    e.onSelect()
    return true
  },

  pushScope: scope => set(s => ({ scopes: [...s.scopes.filter(x => x !== scope), scope] })),
  popScope: scope => set(s => ({ scopes: s.scopes.filter(x => x !== scope || x === 'main') })),

  focusedMeta: () => (get().focusedId ? entries.get(get().focusedId!)?.meta : undefined),
}))

export const focusRegistry = {
  register(entry: Entry) {
    entries.set(entry.id, entry)
  },
  update(id: string, patch: Partial<Entry>) {
    const e = entries.get(id)
    if (e) Object.assign(e, patch)
  },
  unregister(id: string, el: HTMLElement) {
    if (entries.get(id)?.el === el) entries.delete(id)
  },
}

/**
 * Phase IV gaze (R14): the focusable item under a point on the 1440 x 900 stage, or null.
 * With focus=true the highlight moves there (only within the current scope, so a gaze on
 * the page behind an open dialog does nothing). Also marks the item with data-gazed, which
 * makes it grow (styles/index.css).
 */
let gazedEl: HTMLElement | null = null

export function focusAt(x: number, y: number, focus = false): string | null {
  const stage = document.getElementById('stage-root')
  if (!stage) return null
  const r = stage.getBoundingClientRect()
  const scale = r.width / 1440
  const hit = document.elementFromPoint(r.left + x * scale, r.top + y * scale)
  const el = hit?.closest<HTMLElement>('[data-focus-id]') ?? null
  if (el !== gazedEl) {
    gazedEl?.removeAttribute('data-gazed')
    el?.setAttribute('data-gazed', '')
    gazedEl = el
  }
  const id = el?.dataset.focusId ?? null
  if (focus && id) {
    const entry = entries.get(id)
    if (entry && entry.scope === topScope() && useFocus.getState().focusedId !== id) useFocus.getState().setFocus(id)
  }
  return id
}

/** Gaze gone (calibration lost, module stopped): drop the grow effect. */
export function clearGazed() {
  gazedEl?.removeAttribute('data-gazed')
  gazedEl = null
}
