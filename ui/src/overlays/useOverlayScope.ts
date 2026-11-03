import { useEffect, useState } from 'react'
import type { NavigateFunction } from 'react-router-dom'
import { useFocus } from '../store/focus'

/** While an overlay is open the highlight stays inside it; on close it returns to where it was. */
export function useOverlayScope(scope: string) {
  // Read during the first render: the overlay's own autoFocus runs (in a layout effect) before any effect here.
  const [before] = useState(() => useFocus.getState().focusedId)
  useEffect(() => {
    useFocus.getState().pushScope(scope)
    return () => {
      useFocus.getState().popScope(scope)
      useFocus.getState().setFocus(before)
    }
  }, [scope, before])
}

/** Closes a route overlay: back through history, or to `fallback` when opened directly. */
export function closeOverlay(navigate: NavigateFunction, fallback: string) {
  const idx = (window.history.state as { idx?: number } | null)?.idx ?? 0
  if (idx > 0) navigate(-1)
  else navigate(fallback, { replace: true })
}
