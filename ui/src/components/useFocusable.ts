import { useEffect, useLayoutEffect, useRef } from 'react'
import { focusRegistry, useFocus } from '../store/focus'

interface Options {
  onSelect?: () => void
  /** 'main' by default; modals use their own scope. */
  scope?: string
  meta?: Record<string, unknown>
  /** Take the highlight when mounted (each screen's starting point). */
  autoFocus?: boolean
}

/**
 * Makes an element reachable by the highlight. Spread `props` on it.
 * A mouse click also highlights and selects it, for development only:
 * Maestro's real input is gestures.
 */
export function useFocusable<T extends HTMLElement = HTMLDivElement>(id: string, options: Options = {}) {
  const ref = useRef<T>(null)
  const latest = useRef(options)
  latest.current = options
  const focused = useFocus(s => s.focusedId === id)
  const scope = options.scope ?? 'main'

  useLayoutEffect(() => {
    const el = ref.current
    if (!el) return
    focusRegistry.register({ id, el, scope, onSelect: () => latest.current.onSelect?.(), meta: latest.current.meta })
    if (latest.current.autoFocus) useFocus.getState().setFocus(id)
    return () => focusRegistry.unregister(id, el)
  }, [id, scope])

  useEffect(() => {
    focusRegistry.update(id, { meta: options.meta })
  })

  const onClick = () => {
    useFocus.getState().setFocus(id)
    latest.current.onSelect?.()
  }

  return { ref, focused, props: { 'data-focus-id': id, onClick } }
}
