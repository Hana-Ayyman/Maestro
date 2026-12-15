import { create } from 'zustand'
import { currentHour } from '../config/context'
import { sameTheme, themeFor, type Theme } from '../config/themes'

/** The current context theme. Set from load_content.content.theme (controller) or a gallery demo. */
interface ThemeStore {
  theme: Theme
  setTheme: (t: Theme) => void
}

export const useTheme = create<ThemeStore>((set, get) => ({
  // Before any context message: the time-of-day base, neutral accent.
  theme: themeFor({ hour: currentHour() }),
  setTheme: t => {
    if (!sameTheme(get().theme, t)) set({ theme: t })
  },
}))
