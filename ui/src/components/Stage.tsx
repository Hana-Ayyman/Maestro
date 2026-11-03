import { useEffect, useState, type ReactNode } from 'react'

export const STAGE_W = 1440
export const STAGE_H = 900

/**
 * The mockups are fixed 1440×900 frames. The app keeps that frame and scales it to fit
 * the window (letterboxed), so the design looks the same on any display.
 * `reserve` keeps space on the right for the Dev Simulator.
 */
export function Stage({ children, reserve = 0 }: { children: ReactNode; reserve?: number }) {
  const [size, setSize] = useState({ w: window.innerWidth, h: window.innerHeight })
  useEffect(() => {
    const onResize = () => setSize({ w: window.innerWidth, h: window.innerHeight })
    window.addEventListener('resize', onResize)
    return () => window.removeEventListener('resize', onResize)
  }, [])
  const availW = Math.max(320, size.w - reserve)
  const scale = Math.min(availW / STAGE_W, size.h / STAGE_H)
  return (
    <div style={{ position: 'fixed', left: 0, top: 0, width: availW, height: size.h, background: '#000', overflow: 'hidden' }}>
      <div style={{
        position: 'absolute', width: STAGE_W, height: STAGE_H,
        left: (availW - STAGE_W * scale) / 2, top: (size.h - STAGE_H * scale) / 2,
        transform: `scale(${scale})`, transformOrigin: '0 0',
      }}>
        {children}
      </div>
    </div>
  )
}

/** A fixed-size, non-interactive copy of a 1440×900 frame, for gallery thumbnails. */
export function Thumb({ children, width }: { children: ReactNode; width: number }) {
  const scale = width / STAGE_W
  return (
    <div style={{ width, height: STAGE_H * scale, overflow: 'hidden', borderRadius: 10, background: '#000', pointerEvents: 'none' }}>
      <div style={{ width: STAGE_W, height: STAGE_H, transform: `scale(${scale})`, transformOrigin: '0 0' }}>{children}</div>
    </div>
  )
}
