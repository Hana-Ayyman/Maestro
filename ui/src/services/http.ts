/**
 * The REST backend (backend/app.py, http://127.0.0.1:8000). services/api.ts tries it first
 * and falls back to the in-memory mocks when it is not running, so the app (and /gallery,
 * the Dev Simulator, the demo) keeps working with no Python at all.
 *
 * ?backend=off forces the mocks (the gallery uses it, so every thumbnail is reproducible).
 */
export const BACKEND_URL = 'http://127.0.0.1:8000'
const FORCED_OFF = new URLSearchParams(window.location.search).get('backend') === 'off'

export class BackendDown extends Error {}

let up = false
let probing: Promise<boolean> | null = null

async function probe(): Promise<boolean> {
  if (FORCED_OFF) return false
  try {
    const ctrl = new AbortController()
    const timer = setTimeout(() => ctrl.abort(), 800)
    const r = await fetch(`${BACKEND_URL}/users`, { signal: ctrl.signal })
    clearTimeout(timer)
    up = r.ok
  } catch {
    up = false
  }
  return up
}

/** Resolves once the first probe is done; later probes run every 10 s in the background. */
export function backendReady(): Promise<boolean> {
  if (!probing) {
    probing = probe()
    if (!FORCED_OFF) setInterval(() => void probe(), 10_000)
  }
  return probing
}

export const backendUp = () => up

/** Calls the backend; throws BackendDown if it can't be reached (the caller then uses the mocks). */
export async function call<T>(method: string, path: string, body?: unknown): Promise<T> {
  let r: Response
  try {
    r = await fetch(`${BACKEND_URL}${path}`, {
      method, headers: body === undefined ? undefined : { 'Content-Type': 'application/json' },
      body: body === undefined ? undefined : JSON.stringify(body),
    })
  } catch {
    up = false
    throw new BackendDown(path)
  }
  if (r.status === 404 && method === 'GET') return null as T
  if (!r.ok) throw new Error(`${method} ${path}: ${r.status}`)
  return (await r.json()) as T
}

/** The backend's answer, or undefined when it is down (use the mocks). */
export async function remote<T>(method: string, path: string, body?: unknown): Promise<T | undefined> {
  await backendReady()
  if (!up) return undefined
  try {
    return await call<T>(method, path, body)
  } catch (e) {
    if (e instanceof BackendDown) return undefined
    throw e
  }
}
