/**
 * Gaze heatmap: each sample adds a Gaussian blob (radius in stage pixels); the sum is
 * normalised and coloured transparent → blue → green → yellow → red. Drawn on a canvas the
 * size of the 1440 x 900 stage. Computed on a 1/4-size grid, which is plenty for a heatmap.
 * With fullScale (the live layer), red means that many samples on one spot, instead of
 * "the hottest spot of this picture", so a glance stays faint and a long look turns red.
 */
export interface Point { x: number; y: number }

const STOPS: [number, [number, number, number, number]][] = [
  [0, [0, 0, 255, 0]], [0.15, [0, 80, 255, 120]], [0.4, [0, 220, 120, 170]],
  [0.65, [255, 230, 0, 200]], [1, [255, 40, 40, 230]],
]

function colour(t: number): [number, number, number, number] {
  for (let i = 1; i < STOPS.length; i++) {
    const [t1, c1] = STOPS[i]
    const [t0, c0] = STOPS[i - 1]
    if (t <= t1) {
      const f = (t - t0) / (t1 - t0)
      return c0.map((v, k) => Math.round(v + (c1[k] - v) * f)) as [number, number, number, number]
    }
  }
  return STOPS[STOPS.length - 1][1]
}

export function heatGrid(points: Point[], width = 1440, height = 900, radius = 40, cell = 4) {
  const gw = Math.ceil(width / cell)
  const gh = Math.ceil(height / cell)
  const grid = new Float32Array(gw * gh)
  const r = Math.ceil((radius * 2) / cell)
  const sigma2 = 2 * (radius / cell) ** 2
  for (const p of points) {
    const cx = p.x / cell
    const cy = p.y / cell
    for (let y = Math.max(0, Math.floor(cy - r)); y < Math.min(gh, Math.ceil(cy + r)); y++) {
      for (let x = Math.max(0, Math.floor(cx - r)); x < Math.min(gw, Math.ceil(cx + r)); x++) {
        grid[y * gw + x] += Math.exp(-((x - cx) ** 2 + (y - cy) ** 2) / sigma2)
      }
    }
  }
  return { grid, gw, gh, cell }
}

export function renderHeatmap(canvas: HTMLCanvasElement, points: Point[], radius = 40, fullScale?: number) {
  const { width, height } = canvas
  const { grid, gw, gh, cell } = heatGrid(points, width, height, radius)
  let max = 0
  for (const v of grid) max = Math.max(max, v)
  const scale = fullScale ?? max
  const small = new ImageData(gw, gh)
  for (let i = 0; i < grid.length; i++) {
    const [r, g, b, a] = scale ? colour(Math.min(1, grid[i] / scale)) : [0, 0, 0, 0]
    small.data.set([r, g, b, a], i * 4)
  }
  const tmp = document.createElement('canvas')
  tmp.width = gw
  tmp.height = gh
  tmp.getContext('2d')!.putImageData(small, 0, 0)
  const ctx = canvas.getContext('2d')!
  ctx.clearRect(0, 0, width, height)
  ctx.imageSmoothingEnabled = true
  ctx.drawImage(tmp, 0, 0, gw * cell, gh * cell)
  return max
}
