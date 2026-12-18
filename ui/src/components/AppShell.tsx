/**
 * The 1440×900 frame every screen sits in, laid out as in the mockups: sidebar left,
 * tracking card top-right, hint strip above the player bar, toasts bottom-centre.
 * "Who's listening?" is full-bleed in the mockups (Figure 2), so it gets no sidebar,
 * hint strip or player bar.
 *
 * Add to playlist and Help are overlays (Figures 8, 9): when opened from a screen, that
 * screen stays rendered (dimmed) behind them via the router's background location.
 */
import { Navigate, Route, Routes, useLocation, type Location } from 'react-router-dom'
import type { Screen } from '../input/messages'
import { AddToPlaylist } from '../overlays/AddToPlaylist'
import { GlobalStates } from '../overlays/GlobalStates'
import { Help } from '../overlays/Help'
import { Home } from '../screens/Home'
import { Library } from '../screens/Library'
import { NowPlaying } from '../screens/NowPlaying'
import { PlaylistView } from '../screens/PlaylistView'
import { Search } from '../screens/Search'
import { Setup } from '../screens/Setup'
import { Users } from '../screens/Users'
import type { Hint } from '../config/gestures'
import { SETUP_ROUTE } from '../config/screens'
import { useSession } from '../store/session'
import { HintStrip } from './HintStrip'
import { PlayerBar } from './PlayerBar'
import { Sidebar } from './Sidebar'
import { STAGE_ROOT_ID } from './StagePortal'
import { Toasts } from './Toasts'
import { ContextConfirm } from '../overlays/ContextConfirm'
import { ExperimentPanel } from '../overlays/ExperimentPanel'
import { GazeDot } from './GazeDot'
import { GazeHeat } from './GazeHeat'
import { ThemeLayer, useThemeVars } from './ThemeLayer'
import { TrackingCard } from './TrackingCard'

const SIDEBAR_ITEM: Partial<Record<Screen, 'home' | 'search' | 'library' | 'help'>> = {
  home: 'home', search: 'search', library: 'library', playlist: 'library', add_to_playlist: 'library', help: 'help',
}

const SETUP_HINTS: Hint[] = [
  { intents: ['up', 'down', 'left', 'right'], label: 'Move highlight' }, { intents: ['yes'], label: 'Choose' }, { intents: ['back'], label: 'Back' },
]

export function AppShell() {
  const location = useLocation()
  const background = (location.state as { background?: Location } | null)?.background
  const screen = useSession(s => s.currentScreen)
  const signedIn = useSession(s => !!s.activeUserId)
  const fullBleed = screen === 'users'
  // Opened directly (no screen behind it): show Home behind the overlay.
  const behindOverlay = signedIn ? <Home /> : null
  const { style, light, theme } = useThemeVars()

  const screens = (
    <Routes location={background ?? location}>
      <Route path="/users" element={<Users />} />
      <Route path="/home" element={<Home />} />
      <Route path="/now-playing" element={<NowPlaying />} />
      <Route path="/search" element={<Search />} />
      <Route path="/library" element={<Library />} />
      <Route path="/playlist/:id" element={<PlaylistView />} />
      <Route path="/add-to-playlist/:songId" element={behindOverlay} />
      <Route path="/help" element={behindOverlay} />
      <Route path={SETUP_ROUTE} element={<Setup />} />
      <Route path="*" element={<Navigate to="/users" replace />} />
    </Routes>
  )

  return (
    <div className="screen on" id={STAGE_ROOT_ID} style={style} data-light={light} data-theme={`${theme.base} ${theme.accent} ${theme.tint ?? 'none'}`}>
      {!fullBleed && <Sidebar active={location.pathname === SETUP_ROUTE ? 'setup' : screen ? SIDEBAR_ITEM[screen] ?? null : null} />}
      {fullBleed ? screens : <div className="main">{screens}</div>}
      <Routes>
        <Route path="/add-to-playlist/:songId" element={<AddToPlaylist />} />
        <Route path="/help" element={<Help />} />
        <Route path="*" element={null} />
      </Routes>
      <TrackingCard />
      {!fullBleed && <HintStrip screen={screen} hints={location.pathname === SETUP_ROUTE ? SETUP_HINTS : undefined} />}
      {!fullBleed && <PlayerBar />}
      <ThemeLayer theme={theme} />
      <GazeHeat />
      <GazeDot />
      <ExperimentPanel />
      <ContextConfirm />
      <Toasts />
      <GlobalStates />
    </div>
  )
}
