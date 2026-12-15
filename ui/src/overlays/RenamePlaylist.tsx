/**
 * Rename a playlist (Phase IV, the U of CRUD). Same pattern as the confirmation dialog:
 * type with the on-screen keyboard (move the highlight, 👍 / ✓ types a key), then 👍 on
 * "Save". ✊ / Z cancels. After saving, ✊ within 3 s puts the old name back.
 */
import { useEffect, useState } from 'react'
import { E } from '../components/Art'
import { Keyboard, typeKey } from '../components/Keyboard'
import { StagePortal } from '../components/StagePortal'
import { useFocusable } from '../components/useFocusable'
import { useGestureEmoji } from '../components/useGestureEmoji'
import { sound } from '../lib/sound'
import * as api from '../services/api'
import { pushBackHandler, useUi } from '../store/ui'
import type { Playlist } from '../types'
import { useOverlayScope } from './useOverlayScope'

const SCOPE = 'rename'

function SaveButton({ label, onSelect, disabled }: { label: string; onSelect: () => void; disabled: boolean }) {
  const { ref, focused, props } = useFocusable('rename-save', { scope: SCOPE, onSelect })
  return (
    <div ref={ref} {...props} className={focused ? 'target' : ''} style={{
      height: 64, minWidth: 180, borderRadius: 14, display: 'grid', placeItems: 'center', fontWeight: 800, fontSize: 16,
      background: disabled ? 'var(--panel2)' : 'var(--ok)', color: disabled ? 'var(--dim)' : '#06281b', border: '1px solid var(--line)',
    }}>{label}</div>
  )
}

export function RenamePlaylist({ playlist, userId, onClose }: { playlist: Playlist; userId: string; onClose: () => void }) {
  const g = useGestureEmoji()
  const [name, setName] = useState(playlist.name.toLowerCase())
  useOverlayScope(SCOPE)
  useEffect(() => pushBackHandler(onClose), [onClose])

  const save = async () => {
    const clean = name.trim()
    if (!clean || clean === playlist.name.toLowerCase()) return onClose()
    const pretty = clean.replace(/\b\w/g, c => c.toUpperCase())
    const old = await api.renamePlaylist(userId, playlist.id, pretty)
    onClose()
    if (old === null) return
    sound.chime()
    useUi.getState().showToast({
      emoji: '✏️', text: `Renamed to “${pretty}”`, small: `${g('back')} Undo · 3s`,
      undo: () => void api.renamePlaylist(userId, playlist.id, old),
    })
  }

  return (
    <StagePortal>
      <div className="dim" style={{ zIndex: 38 }} />
      <div className="modal" style={{ left: 300, top: 150, width: 840, padding: 28, zIndex: 39 }}>
        <div style={{ fontSize: 12, color: 'var(--accent2)', fontWeight: 800, letterSpacing: 1.2 }}><E>✏️</E> RENAME PLAYLIST</div>
        <div style={{ display: 'flex', gap: 14, marginTop: 14, alignItems: 'center' }}>
          <div style={{ flex: 1, height: 64, borderRadius: 14, background: 'var(--panel2)', border: '2px solid var(--accent)', display: 'flex', alignItems: 'center', padding: '0 18px', fontSize: 26, fontWeight: 800 }}>
            {name}<span style={{ display: 'inline-block', width: 2, height: 26, background: 'var(--accent2)', marginLeft: 2 }} />
          </div>
          <SaveButton label={`${g('yes')} Save`} onSelect={() => void save()} disabled={!name.trim()} />
        </div>
        <div style={{ marginTop: 18 }}>
          <Keyboard idPrefix="rename" scope={SCOPE} autoFocus onKey={k => setName(v => typeKey(v, k).slice(0, 32))} />
        </div>
        <div className="sub" style={{ marginTop: 14 }}>Move to a key and show {g('yes')} to type · {g('back')} cancel</div>
      </div>
    </StagePortal>
  )
}
