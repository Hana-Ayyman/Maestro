/**
 * The mock player: a silent timer over a queue. Player commands come
 * from load_content actions (input/controller.ts) and from selecting songs on screens.
 * Every change gives the Phase 1 §1.7 feedback: toast, sound, and undo where data changes.
 */
import { create } from 'zustand'
import { VOLUME_STEP } from '../config/context'
import { sound } from '../lib/sound'
import * as api from '../services/api'
import type { PlaybackState, Song } from '../types'
import { useSession } from './session'
import { useUi } from './ui'

interface PlayerStore extends PlaybackState {
  /** The active user's favourite song ids. */
  favorites: string[]
  current: () => Song | null
  /** contextId: the playlist id when the queue is a playlist (context CRUD rules use it). */
  contextId: string | null
  playQueue: (songs: Song[], index: number, contextLabel: string | null, contextId?: string | null) => void
  togglePlay: () => void
  pause: (quiet?: boolean) => void
  resume: () => void
  next: () => void
  prev: () => void
  changeVolume: (direction: 1 | -1) => void
  tick: () => void
  loadFavorites: () => Promise<void>
  /** Like / unlike with an undo toast. Defaults to the playing song. */
  setLiked: (liked: boolean, song?: Song | null) => Promise<void>
  stop: () => void
}

const userId = () => useSession.getState().activeUserId ?? 'guest'
const toast = useUi.getState().showToast

export const usePlayer = create<PlayerStore>((set, get) => ({
  queue: [],
  index: 0,
  playing: false,
  positionSec: 0,
  volume: 62,
  contextLabel: null,
  contextId: null,
  favorites: [],

  current: () => get().queue[get().index] ?? null,

  playQueue: (songs, index, contextLabel, contextId = null) => {
    if (!songs.length) return
    set({ queue: songs, index, playing: true, positionSec: 0, contextLabel, contextId })
    void api.play(userId(), songs[index].id, contextLabel)
    sound.tick()
  },

  togglePlay: () => (get().playing ? get().pause() : get().resume()),

  pause: quiet => {
    if (!get().current()) return
    set({ playing: false })
    void api.pause(userId())
    if (!quiet) {
      sound.tick()
      toast({ emoji: '⏸', text: 'Paused' })
    }
  },

  resume: () => {
    const song = get().current()
    if (!song) return
    set({ playing: true })
    void api.play(userId(), song.id, get().contextLabel)
    sound.tick()
    toast({ emoji: '▶️', text: `Playing: ${song.title}` })
  },

  next: () => {
    const { queue, index } = get()
    if (!queue.length) return
    const i = (index + 1) % queue.length
    set({ index: i, positionSec: 0, playing: true })
    void api.next(userId())
    void api.play(userId(), queue[i].id, get().contextLabel)
    sound.tick()
    toast({ emoji: '⏭', text: `Next: ${queue[i].title}` })
  },

  prev: () => {
    const { queue, index, positionSec } = get()
    if (!queue.length) return
    // Like most players: past 3 s, "previous" restarts the song.
    const i = positionSec > 3 ? index : (index - 1 + queue.length) % queue.length
    set({ index: i, positionSec: 0, playing: true })
    void api.prev(userId())
    sound.tick()
    toast({ emoji: '⏮', text: i === index ? `Restart: ${queue[i].title}` : `Previous: ${queue[i].title}` })
  },

  changeVolume: direction => {
    const volume = Math.max(0, Math.min(100, get().volume + direction * VOLUME_STEP))
    set({ volume })
    void api.setVolume(userId(), volume)
    useUi.getState().showVolumeHud()
    sound.click()
    toast({ emoji: '🔊', text: `Volume ${volume}%` })
  },

  tick: () => {
    const { playing, positionSec } = get()
    const song = get().current()
    if (!playing || !song) return
    if (positionSec + 1 >= song.durationSec) {
      const { queue, index } = get()
      set({ index: (index + 1) % queue.length, positionSec: 0 })
    } else set({ positionSec: positionSec + 1 })
  },

  loadFavorites: async () => set({ favorites: await api.getFavoriteIds(userId()) }),

  setLiked: async (liked, song = get().current()) => {
    if (!song) return
    const user = userId()
    if (user === 'guest') {
      toast({ emoji: '👤', text: 'Guest saves nothing', small: 'Pick your profile to keep favorites' })
      return
    }
    if (get().favorites.includes(song.id) === liked) {
      toast({ emoji: liked ? '💜' : '🤍', text: liked ? `“${song.title}” is already a favorite` : `“${song.title}” is not a favorite` })
      return
    }
    const apply = async (value: boolean) => {
      await api.setFavorite(user, song.id, value)
      set(s => ({ favorites: value ? [song.id, ...s.favorites] : s.favorites.filter(id => id !== song.id) }))
    }
    await apply(liked)
    sound.chime()
    toast({
      emoji: liked ? '💜' : '🤍',
      text: liked ? `“${song.title}” added to Favorites` : `“${song.title}” removed from Favorites`,
      small: '✊ Undo · 3s',
      undo: () => void apply(!liked),
    })
  },

  stop: () => set({ queue: [], index: 0, playing: false, positionSec: 0, contextLabel: null, contextId: null }),
}))

/** The silent timer: one tick per second while playing. */
export function startPlayerClock() {
  const timer = setInterval(() => usePlayer.getState().tick(), 1000)
  return () => clearInterval(timer)
}
