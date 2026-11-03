import { useEffect, useState } from 'react'
import * as api from '../services/api'
import type { User, UserId } from '../types'

const cache = new Map<UserId, User | null>()

/** The user for an id, through the service layer (cached; profiles don't change during a session). */
export function useUser(userId: UserId | null): User | null {
  const [user, setUser] = useState<User | null>(userId ? cache.get(userId) ?? null : null)
  useEffect(() => {
    if (!userId) return setUser(null)
    if (cache.has(userId)) return setUser(cache.get(userId)!)
    let live = true
    void api.getUser(userId).then(u => {
      cache.set(userId, u)
      if (live) setUser(u)
    })
    return () => { live = false }
  }, [userId])
  return user
}
