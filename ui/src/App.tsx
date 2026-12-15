import { useEffect, useState } from 'react'
import { Navigate, Route, Routes, useLocation, useNavigate } from 'react-router-dom'
import { AppShell } from './components/AppShell'
import { DevSimulator, SIM_WIDTH } from './components/DevSimulator'
import { Stage } from './components/Stage'
import { useInputController } from './input/controller'
import { startMockContext } from './input/mockContext'
import { startWsAdapter } from './input/wsAdapter'
import { DEMOS } from './screens/demos'
import { Calibrate } from './screens/Calibrate'
import { Heatmap } from './screens/Heatmap'
import { Experiment } from './screens/Experiment'
import { startExperimentCounters } from './store/experiment'
import { startGazeUpload } from './store/gaze'
import { Gallery } from './screens/Gallery'
import { startAudio } from './lib/audio'
import { startPlayerClock } from './store/player'

const SIM_KEY = 'maestro.devSimulatorOpen'

function useSimulatorOpen(): [boolean, () => void] {
  const [open, setOpen] = useState(() => {
    try {
      return localStorage.getItem(SIM_KEY) !== '0'
    } catch {
      return true
    }
  })
  const toggle = () => setOpen(o => {
    try {
      localStorage.setItem(SIM_KEY, o ? '0' : '1')
    } catch {
      // storage blocked: the panel still toggles for this page view
    }
    return !o
  })
  return [open, toggle]
}

/** /?demo=<id> opens the app in one gallery state (screens/demos.ts). Read once at load. */
const DEMO_ID = new URLSearchParams(window.location.search).get('demo')
let demoStarted = false

export default function App() {
  useInputController()
  const navigate = useNavigate()
  const { pathname } = useLocation()
  const [simOpen, toggleSim] = useSimulatorOpen()
  const showSim = import.meta.env.DEV && !['/gallery', '/heatmap', '/experiment'].includes(pathname) && !DEMO_ID

  useEffect(() => {
    const stops = [startWsAdapter(), startMockContext(), startPlayerClock(), startAudio(), startGazeUpload(), startExperimentCounters()]
    return () => stops.forEach(stop => stop())
  }, [])

  useEffect(() => {
    if (!DEMO_ID || demoStarted) return
    demoStarted = true
    const demo = DEMOS.find(d => d.id === DEMO_ID)
    if (demo) void demo.run(navigate)
  }, [navigate])

  return (
    <>
      <Routes>
        <Route path="/" element={<Navigate to="/users" replace />} />
        <Route path="/gallery" element={<Gallery />} />
        <Route path="/heatmap" element={<Heatmap />} />
        <Route path="/experiment" element={<Experiment />} />
        <Route path="/calibrate" element={<Stage><Calibrate /></Stage>} />
        <Route path="*" element={<Stage reserve={showSim && simOpen ? SIM_WIDTH : 0}><AppShell /></Stage>} />
      </Routes>
      {showSim && <DevSimulator open={simOpen} onToggle={toggleSim} />}
    </>
  )
}
