import { useEffect, useState } from 'react'

/** True from `at` until `ms` later; re-renders when it expires. */
export function useRecent(at: number | null | undefined, ms: number): boolean {
  const [, force] = useState(0)
  const live = !!at && Date.now() - at < ms
  useEffect(() => {
    if (!at) return
    const left = at + ms - Date.now()
    if (left <= 0) return
    const t = setTimeout(() => force(n => n + 1), left)
    return () => clearTimeout(t)
  }, [at, ms])
  return live
}
