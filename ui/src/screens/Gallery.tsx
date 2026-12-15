/**
 * /gallery: every screen and state (#1–#22), as live thumbnails of the real app.
 * Each thumbnail is the app itself, opened with /?demo=<id> (screens/demos.ts) and scaled
 * down, so reviewers and the backend team see exactly what runs. Click one to open it full size.
 */
import { Link } from 'react-router-dom'
import { STAGE_H, STAGE_W } from '../components/Stage'
import { DEMOS } from './demos'

export const GALLERY: { n: number; title: string; route?: string }[] = [
  { n: 1, title: "Who's listening?", route: '/users' },
  { n: 2, title: 'Home', route: '/home' },
  { n: 3, title: 'Now Playing', route: '/now-playing' },
  { n: 4, title: 'Search', route: '/search' },
  { n: 5, title: 'Library', route: '/library' },
  { n: 6, title: 'Playlist view', route: '/playlist/:id' },
  { n: 7, title: 'Create / Add to playlist', route: '/add-to-playlist/:songId' },
  { n: 8, title: 'Gesture help', route: '/help' },
  { n: 9, title: 'Tracking card' },
  { n: 10, title: 'Gesture hint strip' },
  { n: 11, title: 'Player bar' },
  { n: 12, title: 'Sidebar' },
  { n: 13, title: 'Toasts (action, undo)' },
  { n: 14, title: 'Volume panel' },
  { n: 15, title: 'Highlight' },
  { n: 16, title: 'Away overlay' },
  { n: 17, title: 'Newcomer prompt' },
  { n: 18, title: 'Mode switch' },
  { n: 19, title: 'Confirmation dialog' },
  { n: 20, title: 'Connection states' },
  { n: 21, title: 'Empty states' },
  { n: 22, title: 'Loading skeletons' },
  { n: 23, title: 'Phase IV · context theme: time of day × gender' },
  { n: 24, title: 'Phase IV · context theme: facial expression' },
  { n: 25, title: 'Phase IV · context theme: objects and age' },
]

const THUMB_W = 300
const SCALE = THUMB_W / STAGE_W

function Thumbnail({ id, label }: { id: string; label: string }) {
  const src = `/?demo=${id}&bridge=off&backend=off`
  return (
    <a href={src} target="_blank" rel="noreferrer" className="block group" title={`Open #${id} full size`}>
      <div className="rounded-xl overflow-hidden border border-line group-hover:border-accent" style={{ width: THUMB_W, height: STAGE_H * SCALE, background: '#000' }}>
        <iframe src={src} title={`#${id}`} loading="lazy" tabIndex={-1}
          style={{ width: STAGE_W, height: STAGE_H, border: 0, transform: `scale(${SCALE})`, transformOrigin: '0 0', pointerEvents: 'none' }} />
      </div>
      <div className="text-[12.5px] mt-1.5"><b className="text-accent2">#{id}</b> <span className="text-muted">{label}</span></div>
    </a>
  )
}

export function Gallery() {
  return (
    <div className="overflow-y-auto bg-bg text-text p-10" style={{ height: '100vh' }}>
      <div className="flex items-baseline gap-4">
        <h1 className="text-[34px] font-extrabold tracking-tight">Maestro · screen gallery</h1>
        <Link to="/users" className="text-accent2 font-bold">Open the app →</Link>
      </div>
      <p className="text-muted mt-2">
        Every screen and state (#1–#22), and the Phase IV context themes (#23–#25), live. Numbers 1–8 are the Phase 1 screens (§1.10, Hana’s mockups).
        Click a thumbnail to open that state full size.
      </p>
      <div className="space-y-7 mt-8">
        {GALLERY.map(entry => (
          <section key={entry.n}>
            <div className="flex items-baseline gap-3 mb-3">
              <span className="rounded-lg bg-panel2 px-2 py-0.5 text-sm font-extrabold text-accent2">#{entry.n}</span>
              <b className="text-[18px]">{entry.title}</b>
              {entry.route && <span className="text-dim text-[12px] font-mono">{entry.route}</span>}
            </div>
            <div className="flex flex-wrap gap-5">
              {DEMOS.filter(d => d.n === entry.n).map(d => <Thumbnail key={d.id} id={d.id} label={d.label} />)}
            </div>
          </section>
        ))}
      </div>
    </div>
  )
}
