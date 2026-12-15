/**
 * R13-D with the heuristic-evaluation fix (H5 error prevention): when a skip follows an angry
 * face, the context module proposes removing the song from its playlist and this dialog asks.
 * 👍 / ✓ removes it (✊ within 3 s puts it back); ✊ / Z keeps it. Closes by itself after 8 s.
 */
import { useEffect } from 'react'
import { sound } from '../lib/sound'
import * as api from '../services/api'
import { useUi } from '../store/ui'
import { ConfirmDialog } from './ConfirmDialog'

const AUTO_CLOSE_MS = 8000

export function ContextConfirm() {
  const confirm = useUi(s => s.contextConfirm)
  const close = () => useUi.setState({ contextConfirm: null })
  useEffect(() => {
    if (!confirm) return
    const t = setTimeout(close, AUTO_CLOSE_MS)
    return () => clearTimeout(t)
  }, [confirm])
  if (!confirm) return null
  const remove = async () => {
    close()
    const { userId, playlist_id, song_id } = confirm
    await api.removeSongFromPlaylist(userId, playlist_id, song_id)
    sound.chime()
    useUi.getState().showToast({
      emoji: '🗑️', text: 'Removed from the playlist', small: '✊ Undo · 3s',
      undo: () => void api.addSongToPlaylist(userId, playlist_id, song_id),
    })
  }
  return <ConfirmDialog icon="😠" title={confirm.text} text="You skipped it right after frowning. Maestro can take it out of this playlist."
    confirmLabel="Remove" onConfirm={() => void remove()} onCancel={close} />
}
