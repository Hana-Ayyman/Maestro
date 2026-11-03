/**
 * The one place input reaches the UI. Adapters publish Maestro messages here;
 * the controller, mock context and feedback components subscribe. The UI never
 * touches the socket or the camera directly.
 *
 * origin: 'ws' = came through the bridge from the team server;
 *         'local' = Dev Simulator or the in-browser mock context.
 */
import type { MaestroMessage, MessageOf, MessageType } from './messages'

export type Origin = 'ws' | 'local'
type Handler<T> = (message: T, origin: Origin) => void

const handlers = new Map<string, Set<Handler<MaestroMessage>>>()

export const inputBus = {
  publish(message: MaestroMessage, origin: Origin = 'local') {
    for (const key of [message.type, '*']) handlers.get(key)?.forEach(h => h(message, origin))
  },

  subscribe<T extends MessageType>(type: T, handler: Handler<MessageOf<T>>): () => void {
    return this.subscribeRaw(type, handler as Handler<MaestroMessage>)
  },

  /** Every message, for logs and the Dev Simulator's feed. */
  subscribeAll(handler: Handler<MaestroMessage>): () => void {
    return this.subscribeRaw('*', handler)
  },

  subscribeRaw(key: string, handler: Handler<MaestroMessage>): () => void {
    if (!handlers.has(key)) handlers.set(key, new Set())
    handlers.get(key)!.add(handler)
    return () => handlers.get(key)?.delete(handler)
  },
}
