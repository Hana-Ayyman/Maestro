import type { CSSProperties } from 'react'

/** Abstract album art, ported from the mockups' art(i, size, rad): 10 gradients × 5 shapes. */
const PALS: [string, string][] = [
  ['#7C5CFF', '#FF6FB5'], ['#00C2A8', '#1E5BFF'], ['#FFB547', '#FF5C7A'], ['#3DDC97', '#0E7C66'], ['#5AC8FA', '#7C5CFF'],
  ['#FF8A5B', '#7A2E8E'], ['#E9E36B', '#2FA37A'], ['#B48CFF', '#3A2C7A'], ['#FF5C7A', '#2B1D3A'], ['#44E0FF', '#2E3A8C'],
]

/** The first colour of an art palette, for headers tinted to match (Figure 7). */
export const artColor = (i: number) => PALS[((i % PALS.length) + PALS.length) % PALS.length][0]

function Shape({ i }: { i: number }) {
  switch (i % 5) {
    case 0: return <><circle cx="70" cy="40" r="28" fill="rgba(255,255,255,.22)" /><circle cx="30" cy="78" r="18" fill="rgba(0,0,0,.18)" /></>
    case 1: return <rect x="18" y="18" width="64" height="64" rx="10" transform="rotate(18 50 50)" fill="rgba(255,255,255,.18)" />
    case 2: return <><path d="M0 70 Q25 45 50 70 T100 70 V100 H0Z" fill="rgba(0,0,0,.22)" /><circle cx="72" cy="30" r="12" fill="rgba(255,255,255,.35)" /></>
    case 3: return <path d="M10 90 L50 15 L90 90Z" fill="rgba(255,255,255,.18)" />
    default: return <><circle cx="50" cy="50" r="34" fill="none" stroke="rgba(255,255,255,.3)" strokeWidth="6" /><circle cx="50" cy="50" r="14" fill="rgba(0,0,0,.25)" /></>
  }
}

/** size in px, or 'fill' for the card art that fills its column (the mockups' artFill). */
export function Art({ i, size, radius }: { i: number; size: number | 'fill'; radius?: number }) {
  const [a, b] = PALS[((i % PALS.length) + PALS.length) % PALS.length]
  const box = size === 'fill' ? { width: '100%', aspectRatio: '1' } : { width: size, height: size }
  return (
    <div className="art" style={{ ...box, borderRadius: radius, background: `linear-gradient(135deg,${a},${b})` }}>
      <svg viewBox="0 0 100 100" width="100%" height="100%" preserveAspectRatio="none"><Shape i={i} /></svg>
    </div>
  )
}

export const E = ({ children, className = '', style }: { children: string; className?: string; style?: CSSProperties }) =>
  <span className={`emoji ${className}`} style={style}>{children}</span>
