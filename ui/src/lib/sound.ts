/**
 * Feedback sounds (Phase 1 §1.7). Synthesised with the Web Audio API so the
 * app needs no audio files. Each call is a short tone; failures (no audio
 * context, autoplay blocked) are ignored so the UI never breaks over sound.
 */

let ctx: AudioContext | null = null

function context(): AudioContext | null {
  try {
    if (!ctx) ctx = new AudioContext()
    if (ctx.state === 'suspended') void ctx.resume()
    return ctx
  } catch {
    return null
  }
}

function tone(freq: number, duration: number, gain = 0.08, type: OscillatorType = 'sine', delay = 0) {
  const ac = context()
  if (!ac) return
  const osc = ac.createOscillator()
  const vol = ac.createGain()
  const t0 = ac.currentTime + delay
  osc.type = type
  osc.frequency.setValueAtTime(freq, t0)
  vol.gain.setValueAtTime(gain, t0)
  vol.gain.exponentialRampToValueAtTime(0.0001, t0 + duration)
  osc.connect(vol).connect(ac.destination)
  osc.start(t0)
  osc.stop(t0 + duration)
}

export const sound = {
  /** Soft click: focus moved or item selected. */
  click: () => tone(900, 0.05, 0.05, 'triangle'),
  /** Short tick: player change (next, previous, volume). */
  tick: () => tone(1400, 0.03, 0.04, 'square'),
  /** Two-note chime: data changed (favourite, added to playlist). */
  chime: () => {
    tone(660, 0.12, 0.07)
    tone(990, 0.18, 0.07, 'sine', 0.1)
  },
  /** Low warning: destructive confirm dialog opened. */
  warn: () => tone(220, 0.25, 0.08, 'sawtooth'),
}
