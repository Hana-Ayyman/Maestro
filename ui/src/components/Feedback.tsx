/** Loading skeletons (#22) and empty states (#21), in the mockups' panel style. */
import type { CSSProperties, ReactNode } from 'react'
import { E } from './Art'

export function Skeleton({ w, h, r = 10, style }: { w: number | string; h: number | string; r?: number; style?: CSSProperties }) {
  return <div className="skel" style={{ width: w, height: h, borderRadius: r, ...style }} />
}

/** A card-shaped skeleton matching .card (art + two text lines). */
export function CardSkeleton() {
  return (
    <div className="card">
      <Skeleton w="100%" h={0} style={{ aspectRatio: '1', height: 'auto', marginBottom: 12 }} />
      <Skeleton w="70%" h={13} r={6} />
      <Skeleton w="45%" h={11} r={6} style={{ marginTop: 8 }} />
    </div>
  )
}

export function RowSkeleton({ rows = 5 }: { rows?: number }) {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 12, marginTop: 8 }}>
      {Array.from({ length: rows }, (_, i) => (
        <div key={i} style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
          <Skeleton w={38} h={38} r={5} />
          <div style={{ flex: 1 }}><Skeleton w="40%" h={13} r={6} /><Skeleton w="22%" h={11} r={6} style={{ marginTop: 6 }} /></div>
        </div>
      ))}
    </div>
  )
}

/** Every empty state names the gesture that fixes it (gallery #21). */
export function EmptyState({ icon, title, hint, children }: { icon: string; title: string; hint: string; children?: ReactNode }) {
  return (
    <div style={{ background: 'var(--panel)', border: '1px dashed var(--line)', borderRadius: 18, padding: '28px 26px', display: 'flex', alignItems: 'center', gap: 20, maxWidth: 760 }}>
      <E style={{ fontSize: 44 }}>{icon}</E>
      <div>
        <div style={{ fontWeight: 800, fontSize: 19 }}>{title}</div>
        <div style={{ color: 'var(--muted)', fontSize: 14.5, marginTop: 6 }}>{hint}</div>
        {children}
      </div>
    </div>
  )
}
