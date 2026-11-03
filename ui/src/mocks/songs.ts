import type { Song } from '../types'

const s = (id: number, title: string, artist: string, album: string, time: string): Song => {
  const [m, sec] = time.split(':').map(Number)
  return { id: `s${id}`, title, artist, album, durationSec: m * 60 + sec, art: id - 1 }
}

/** Fictional songs. s1–s10 are the mockups' SONGS list, in the same order (same art). */
export const SONGS: Song[] = [
  s(1, 'Neon Tides', 'Lumen Park', 'Afterglow', '3:41'),
  s(2, 'Paper Satellites', 'The Quiet Hours', 'Orbit Notes', '4:05'),
  s(3, 'Midnight Orchard', 'Sora Vale', 'Orchard Sessions', '3:18'),
  s(4, 'Glasshouse', 'Kito & Rae', 'Glass', '2:57'),
  s(5, 'Slow Burn Avenue', 'Northwind', 'Avenue', '3:52'),
  s(6, 'Amber Static', 'Delta June', 'Static Bloom', '4:20'),
  s(7, 'Low Tide Letters', 'Marlow', 'Letters', '3:09'),
  s(8, 'Cloudline', 'Ivo Reyes', 'Cloudline', '3:33'),
  s(9, 'Velvet Arcade', 'Halcyon Kids', 'Arcade Nights', '2:49'),
  s(10, 'Driftwood Radio', 'June Ochre', 'Ochre', '3:26'),
  s(11, 'Copper Skyline', 'Atlas Bloom', 'Skylines', '3:58'),
  s(12, 'Sunday Kettle', 'Mira Lane', 'Small Rooms', '3:12'),
  s(13, 'Pulse Runner', 'Volt District', 'Overdrive', '3:27'),
  s(14, 'Quiet Library', 'Ada Fenn', 'Margins', '4:41'),
  s(15, 'Qamar Street', 'Layla Haddad', 'Old Cairo Nights', '4:15'),
  s(16, 'Rain on Tin', 'Harbor & Pine', 'Weatherproof', '3:44'),
  s(17, 'Old Polaroids', 'The Reruns', 'Rewind', '3:05'),
  s(18, '3 A.M. Ferry', 'Night Signal', 'Crossings', '4:02'),
  s(19, 'Heartbeat Sprint', 'Kinetic', 'Interval', '2:58'),
  s(20, 'Paper Lanterns', 'Sora Vale', 'Orchard Sessions', '3:36'),
  s(21, 'Morning Ledger', 'Ada Fenn', 'Margins', '3:20'),
  s(22, 'Saffron Road', 'Layla Haddad', 'Old Cairo Nights', '4:48'),
  s(23, 'Last Bus Home', 'Night Signal', 'Crossings', '3:39'),
  s(24, 'Iron Steps', 'Volt District', 'Overdrive', '3:14'),
  s(25, 'Window Seat', 'Harbor & Pine', 'Weatherproof', '3:51'),
  s(26, 'Oud at Dusk', 'Tarek Mansour Trio', 'Dusk', '5:02'),
  s(27, 'Retro Arcade Love', 'The Reruns', 'Rewind', '3:23'),
  s(28, 'Northern Lights', 'Lumen Park', 'Afterglow', '4:09'),
  s(29, 'Focus Grid', 'Ada Fenn', 'Margins', '3:47'),
  s(30, 'Coastline Drive', 'Kito & Rae', 'Glass', '3:30'),
]
