import { useEffect, useState } from 'react'

/**
 * Runs an async loader whenever `deps` change and exposes its result.
 * Keeps the previous `data` while reloading, so screens can show the old
 * content with a skeleton instead of flashing empty. Results from a stale
 * call (deps changed before it resolved) are dropped.
 */
export function useAsync<T>(fn: () => Promise<T>, deps: unknown[]): { data: T | null; loading: boolean } {
  const [data, setData] = useState<T | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let cancelled = false
    setLoading(true)
    fn().then(
      result => {
        if (cancelled) return
        setData(result)
        setLoading(false)
      },
      () => {
        if (!cancelled) setLoading(false)
      },
    )
    return () => {
      cancelled = true
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps)

  return { data, loading }
}
