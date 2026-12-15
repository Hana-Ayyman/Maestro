/**
 * Context themes (docs/context-rules.md §8.3). The only place theme colours live.
 *
 * The context module sends `content.theme = {base, accent, tint, scale}` with every
 * load_content; the in-browser mock context computes the same with themeFor().
 *   base   ← time of day   (background, panels, sidebar, player bar)
 *   accent ← gender        (logo, headings, tiles, progress bars, glows)
 *   tint   ← object, else emotion (a colour wash over the whole screen)
 *   scale  ← age band      (seniors get 25 % larger text and targets)
 *
 * Never themed: gesture feedback stays #7C5CFF and OK stays #3DDC97 (CLAUDE.md), so a
 * recognised gesture always looks the same. Those live in --gesture / --ok.
 */
import type { TimeOfDay } from '../types'

export type Base = TimeOfDay
export type Accent = 'female' | 'male' | 'neutral'
export type Tint = 'happy' | 'sad' | 'angry' | 'surprise' | 'focus' | 'energetic'
export type Gender = 'female' | 'male'
export type AgeBand = 'child' | 'adult' | 'senior'
export type Emotion = 'neutral' | 'happy' | 'surprise' | 'sad' | 'angry' | 'disgust' | 'fear' | 'contempt'

export interface Theme {
  base: Base
  accent: Accent
  tint: Tint | null
  scale: number
}

interface BaseVars {
  label: string
  light: boolean
  bg: string; panel: string; panel2: string; line: string
  side: string; hints: string; player: string
  text: string; muted: string; dim: string
  /** Glow at the top of "Who's listening?" and behind Now Playing. */
  hero: string
}

export const BASES: Record<Base, BaseVars> = {
  morning: {
    label: 'Morning · warm sunrise', light: false,
    bg: '#17120D', panel: '#221A13', panel2: '#2C2219', line: '#3D3024',
    side: '#100C08', hints: '#1B150F', player: '#100C08',
    text: '#FFF5EA', muted: '#D2BDA6', dim: '#9C8670', hero: '#7A4A1C',
  },
  afternoon: {
    label: 'Afternoon · bright daylight', light: true,
    bg: '#EEF2F7', panel: '#FFFFFF', panel2: '#E2E8F1', line: '#C9D2DF',
    side: '#E1E7F0', hints: '#E7ECF3', player: '#DCE3ED',
    text: '#121826', muted: '#46526A', dim: '#5F6B80', hero: '#A9C3EA',
  },
  evening: {
    label: 'Evening · purple night (mockups)', light: false,
    bg: '#0E0F14', panel: '#16181F', panel2: '#1E2029', line: '#2A2D38',
    side: '#0A0B0F', hints: '#121319', player: '#0A0B0F',
    text: '#F2F3F7', muted: '#9AA0B2', dim: '#7A8095', hero: '#2A1F5C',
  },
  night: {
    label: 'Night · dimmed, low blue', light: false,
    bg: '#060709', panel: '#0E0F13', panel2: '#14151B', line: '#1F2027',
    side: '#040506', hints: '#09090C', player: '#040506',
    text: '#DCD6CB', muted: '#9A9384', dim: '#757062', hero: '#2A1A0C',
  },
}

interface AccentVars {
  label: string
  /** accent, accent2 (lighter, used for text on dark), partner (logo gradient). */
  dark: { accent: string; accent2: string; partner: string }
  /** On the light afternoon base, accent2 is used as text too, so it must be darker. */
  light: { accent: string; accent2: string; partner: string }
}

export const ACCENTS: Record<Accent, AccentVars> = {
  female: {
    label: 'Female · rose',
    dark: { accent: '#FF4F98', accent2: '#FF9CC6', partner: '#C46BFF' },
    light: { accent: '#D61F6E', accent2: '#B0185A', partner: '#9B3FD6' },
  },
  male: {
    label: 'Male · blue / teal',
    dark: { accent: '#2F8CFF', accent2: '#83C3FF', partner: '#00C2A8' },
    light: { accent: '#1565D8', accent2: '#0E4FA8', partner: '#00897A' },
  },
  neutral: {
    label: 'Unknown · Maestro purple',
    dark: { accent: '#7C5CFF', accent2: '#A58BFF', partner: '#FF6FB5' },
    light: { accent: '#5B3BE0', accent2: '#4A2DC4', partner: '#D6408E' },
  },
}

export const TINTS: Record<Tint, { label: string; emoji: string; color: string }> = {
  happy: { label: 'Happy · golden glow', emoji: '😊', color: '#FFC23D' },
  sad: { label: 'Sad · soft blue', emoji: '😢', color: '#4F8DFF' },
  angry: { label: 'Angry · calming green', emoji: '😠', color: '#22C98A' },
  surprise: { label: 'Surprised · violet', emoji: '😮', color: '#C06BFF' },
  focus: { label: 'Cup · coffee focus', emoji: '☕', color: '#C98A44' },
  energetic: { label: 'Bottle · energetic', emoji: '⚡', color: '#FF6A2B' },
}

export const EMOTION_EMOJI: Record<Emotion, string> = {
  neutral: '😐', happy: '😊', surprise: '😮', sad: '😢', angry: '😠', disgust: '🤢', fear: '😨', contempt: '😒',
}

/** Gesture feedback colours: never themed. */
export const GESTURE = { gesture: '#7C5CFF', gesture2: '#A58BFF', gestureRgb: '124,92,255', ok: '#3DDC97' }

export const DEFAULT_THEME: Theme = { base: 'evening', accent: 'neutral', tint: null, scale: 1 }

const hexRgb = (hex: string) => {
  const n = parseInt(hex.slice(1), 16)
  return `${(n >> 16) & 255},${(n >> 8) & 255},${n & 255}`
}

/** CSS variables for a theme, set on the stage root (AppShell) and on gallery thumbnails. */
export function themeVars(t: Theme): Record<string, string> {
  const b = BASES[t.base] ?? BASES.evening
  const a = (ACCENTS[t.accent] ?? ACCENTS.neutral)[b.light ? 'light' : 'dark']
  const tint = t.tint ? TINTS[t.tint] : null
  return {
    '--bg': b.bg, '--panel': b.panel, '--panel2': b.panel2, '--line': b.line,
    '--side': b.side, '--hints': b.hints, '--player': b.player,
    '--text': b.text, '--muted': b.muted, '--dim': b.dim, '--hero': b.hero,
    '--accent': a.accent, '--accent2': a.accent2, '--pink': a.partner, '--accent-rgb': hexRgb(a.accent),
    '--gesture': GESTURE.gesture, '--gesture2': GESTURE.gesture2, '--gesture-rgb': GESTURE.gestureRgb, '--ok': GESTURE.ok,
    '--tint': tint?.color ?? 'transparent', '--tint-rgb': tint ? hexRgb(tint.color) : '0,0,0',
    '--tint-on': tint ? '1' : '0',
    '--scale': String(t.scale || 1),
    'color-scheme': b.light ? 'light' : 'dark',
  }
}

/** Same rules as context/theme.py, for the in-browser mock context and the gallery. */
export function themeFor(o: {
  hour: number; gender?: Gender | null; emotion?: Emotion | null; object?: string | null; ageBand?: AgeBand | null
}): Theme {
  const h = o.hour < 5 ? o.hour + 24 : o.hour
  const base: Base = h < 12 ? 'morning' : h < 18 ? 'afternoon' : h < 23 ? 'evening' : 'night'
  const accent: Accent = o.gender ?? 'neutral'
  const objectTint: Record<string, Tint> = { cup: 'focus', bottle: 'energetic' }
  const emotionTint: Partial<Record<Emotion, Tint>> = {
    happy: 'happy', sad: 'sad', fear: 'sad', angry: 'angry', disgust: 'angry', contempt: 'angry', surprise: 'surprise',
  }
  const tint = (o.object && objectTint[o.object]) || (o.emotion && emotionTint[o.emotion]) || null
  return { base, accent, tint, scale: o.ageBand === 'senior' ? 1.25 : 1 }
}

export function sameTheme(a: Theme, b: Theme) {
  return a.base === b.base && a.accent === b.accent && a.tint === b.tint && a.scale === b.scale
}
