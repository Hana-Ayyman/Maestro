/**
 * Real playback behind the player store. One <audio> element mirrors the
 * store: song change loads a file, playing/paused and volume follow, and the
 * queue advances when a file ends. The files are CC0 tracks from
 * HoliznaCC0's "Winter Lofi" (Free Music Archive), in public/audio/.
 * Each fictional song maps to one of them by its art index.
 */
import { usePlayer } from '../store/player'

const TRACKS = [
  '/audio/01-2-hour-delay.mp3',
  '/audio/02-winter-blues.mp3',
  '/audio/03-first-snow.mp3',
  '/audio/04-snow-drift.mp3',
  '/audio/05-fire-place.mp3',
]

export function startAudio() {
  const audio = new Audio()
  audio.preload = 'auto'
  let songId: string | null = null
  let lastPos = 0

  const sync = () => {
    const s = usePlayer.getState()
    const song = s.current()
    if (!song) {
      if (songId) { audio.pause(); audio.removeAttribute('src'); songId = null }
      return
    }
    if (song.id !== songId) {
      songId = song.id
      audio.src = TRACKS[song.art % TRACKS.length]
    } else if (s.positionSec === 0 && lastPos > 1) {
      audio.currentTime = 0 // "previous" past 3 s restarts the song
    }
    lastPos = s.positionSec
    audio.volume = s.volume / 100
    if (s.playing && audio.paused) {
      // Chrome refuses play() before the first click or key on the page; the
      // demo runs with --autoplay-policy=no-user-gesture-required (TASKS.md).
      void audio.play().catch(() => {})
    } else if (!s.playing && !audio.paused) {
      audio.pause()
    }
  }

  audio.addEventListener('ended', () => {
    const { queue, index } = usePlayer.getState()
    if (queue.length) usePlayer.setState({ index: (index + 1) % queue.length, positionSec: 0 })
  })

  const unsubscribe = usePlayer.subscribe(sync)
  sync()
  return () => {
    unsubscribe()
    audio.pause()
    audio.removeAttribute('src')
  }
}
