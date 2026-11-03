/**
 * The on-screen keyboard, ported from the mockups' air keyboard (Figure 5): the same
 * 10-column QWERTY grid and 54 px keys. In Phase II a key is chosen by moving the highlight
 * onto it and showing 👍 / ✓ (no dwell). The mockups' "✊ esc" key is now "clear": ✊ already
 * means back everywhere.
 */
import type { CSSProperties } from 'react'
import { useFocusable } from './useFocusable'

const LETTERS = 'QWERTYUIOPASDFGHJKL⌫ZXCVBNM'.split('')

function Key({ k, idPrefix, scope, onKey, autoFocus, wide, label, style }: {
  k: string; idPrefix: string; scope: string; onKey: (k: string) => void; autoFocus?: boolean; wide?: boolean; label?: string; style?: CSSProperties
}) {
  const { ref, focused, props } = useFocusable(`${idPrefix}-key-${k}`, { scope, onSelect: () => onKey(k), autoFocus })
  return <div ref={ref} {...props} className={`key ${wide ? 'wide' : ''} ${focused ? 'target' : ''}`} style={style}>{label ?? k}</div>
}

export function Keyboard({ idPrefix, scope = 'main', onKey, autoFocus }: {
  idPrefix: string; scope?: string; onKey: (key: string) => void; autoFocus?: boolean
}) {
  return (
    <div className="kbd">
      {LETTERS.map((k, i) => (
        <Key key={k} k={k} idPrefix={idPrefix} scope={scope} onKey={onKey} autoFocus={autoFocus && i === 0}
          style={k === '⌫' ? { color: 'var(--warn)' } : undefined} />
      ))}
      <Key k="SPACE" label="␣ space" wide idPrefix={idPrefix} scope={scope} onKey={onKey} style={{ gridColumn: 'span 2' }} />
      <Key k="CLEAR" label="✕ clear" idPrefix={idPrefix} scope={scope} onKey={onKey} style={{ fontSize: 13, color: 'var(--accent2)' }} />
    </div>
  )
}

/** Applies a key to a text value. */
export function typeKey(value: string, key: string): string {
  if (key === '⌫') return value.slice(0, -1)
  if (key === 'SPACE') return value + ' '
  if (key === 'CLEAR') return ''
  return value + key.toLowerCase()
}
