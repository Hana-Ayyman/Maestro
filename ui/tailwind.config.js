/** Colours are the Phase 1 / mockup tokens (design/Maestro_mockups.html). */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        bg: '#0E0F14', panel: '#16181F', panel2: '#1E2029', line: '#2A2D38',
        text: '#F2F3F7', muted: '#9AA0B2', dim: '#6B7084',
        accent: '#7C5CFF', accent2: '#A58BFF', ok: '#3DDC97', warn: '#FFB547', bad: '#FF5C7A', pink: '#FF6FB5',
      },
      fontFamily: { sans: ['Inter', 'system-ui', 'sans-serif'] },
    },
  },
  plugins: [],
}
