/**
 * Context theme on screen (docs/context-rules.md §8.3): the tint wash over the stage and a
 * small badge naming which contexts produced the current look, so the change is visible
 * and explainable at the demo. The colours themselves are CSS variables on the stage root
 * (see useThemeVars in AppShell).
 */
import { ACCENTS, BASES, TINTS, themeVars, type Theme } from '../config/themes'
import { useTheme } from '../store/theme'

export function useThemeVars(override?: Theme) {
  const theme = useTheme(s => s.theme)
  const t = override ?? theme
  return { style: themeVars(t) as React.CSSProperties, light: BASES[t.base]?.light ?? false, theme: t }
}

export function ThemeLayer({ theme }: { theme: Theme }) {
  const tint = theme.tint ? TINTS[theme.tint] : null
  return (
    <>
      <div className="tint-layer" aria-hidden />
      <div className="theme-badge" aria-label="Current context theme">
        <span>🕒 {BASES[theme.base].label.split(' · ')[0]}</span>
        <span>{theme.accent === 'female' ? '♀' : theme.accent === 'male' ? '♂' : '◎'} {ACCENTS[theme.accent].label.split(' · ')[0]}</span>
        {tint && <span className="tint">{tint.emoji} {tint.label.split(' · ')[0]}</span>}
        {theme.scale > 1 && <span>🔍 Large ×{theme.scale}</span>}
      </div>
    </>
  )
}
