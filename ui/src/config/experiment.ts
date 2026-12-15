/**
 * Phase IV experiment (docs/experiment/protocol.md): 3 input methods x 4 tasks, 10 people,
 * condition order from a Latin square. The only place the tasks and conditions live.
 */
import * as api from '../services/api'
import { usePlayer } from '../store/player'

export type Condition = 'hand' | 'maestro' | 'gaze'

export const CONDITIONS: Record<Condition, { label: string; how: string }> = {
  hand: { label: 'Hand poses', how: 'Hold a hand pose still (👍 ✊ 👉 ☝️ …). Hold 🤟 never needed.' },
  maestro: { label: 'Maestro (air gestures, $1)', how: 'Draw in the air with your index finger: swipes, circle, check, Z.' },
  gaze: { label: 'Gaze + 👍', how: 'Look at an item for a moment to highlight it, then 👍 to select. Other actions with hand poses.' },
}

/** Latin square rows; participant n uses row (n - 1) % 3. */
export const LATIN: Condition[][] = [['hand', 'maestro', 'gaze'], ['maestro', 'gaze', 'hand'], ['gaze', 'hand', 'maestro']]
export const orderFor = (n: number) => LATIN[(Math.max(1, n) - 1) % 3]

/** The experiment profile: Hana's library has every playlist the tasks use. */
export const EXPERIMENT_USER = 'U2'
export const TASK_LIMIT_MS = 120_000

export interface Task {
  id: string
  prompt: string
  /** Runs before the task (puts the app in the same starting state every time). */
  setup: () => Promise<void>
  /** Checked twice a second while the task runs. `state` survives between checks. */
  done: (state: Record<string, unknown>) => Promise<boolean>
  /** Undo what the task changed, so the next condition starts the same. */
  cleanup: () => Promise<void>
}

const U = EXPERIMENT_USER
const playlistByName = (name: string) => api.findPlaylistByName(U, name)

export const TASKS: Task[] = [
  {
    id: 'play_playlist', prompt: 'Play the “Workout” playlist.',
    setup: async () => usePlayer.getState().stop(),
    done: async () => usePlayer.getState().playing && usePlayer.getState().contextLabel === 'Workout',
    cleanup: async () => usePlayer.getState().pause(true),
  },
  {
    id: 'set_volume', prompt: 'Set the volume to about 30 %.',
    setup: async () => usePlayer.setState({ volume: 70 }),
    done: async () => Math.abs(usePlayer.getState().volume - 30) <= 5,
    cleanup: async () => usePlayer.setState({ volume: 62 }),
  },
  {
    id: 'add_song', prompt: 'Add “Glasshouse” to the “Rainy Days” playlist.',
    setup: async () => {
      const p = await playlistByName('Rainy Days')
      if (p?.songIds.includes('s4')) await api.removeSongFromPlaylist(U, p.id, 's4')
    },
    done: async () => !!(await playlistByName('Rainy Days'))?.songIds.includes('s4'),
    cleanup: async () => {
      const p = await playlistByName('Rainy Days')
      if (p?.songIds.includes('s4')) await api.removeSongFromPlaylist(U, p.id, 's4')
    },
  },
  {
    id: 'delete_undo', prompt: 'Delete the “Throwbacks” playlist, then undo it.',
    setup: async () => {},
    done: async state => {
      const exists = !!(await playlistByName('Throwbacks'))
      if (!exists) state.deleted = true
      return exists && !!state.deleted
    },
    cleanup: async () => {},
  },
]
