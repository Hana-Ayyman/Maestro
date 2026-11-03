import { useEffect, useState, type ReactNode } from 'react'
import { createPortal } from 'react-dom'

export const STAGE_ROOT_ID = 'stage-root'

/** Renders into the 1440×900 frame itself, so dialogs and overlays cover the whole screen
 *  (sidebar, player bar and all), as the mockups' .dim + .modal do. */
export function StagePortal({ children }: { children: ReactNode }) {
  const [root, setRoot] = useState<HTMLElement | null>(() => document.getElementById(STAGE_ROOT_ID))
  useEffect(() => {
    if (!root) setRoot(document.getElementById(STAGE_ROOT_ID))
  }, [root])
  return root ? createPortal(children, root) : null
}
