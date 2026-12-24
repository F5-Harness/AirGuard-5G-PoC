import type { Run, Sample } from './schema'

export type Point = [x_m: number, y_m: number, z_m: number]

export interface TrackState {
  id: string
  current: Sample
  position: Point // vị trí cuối còn thấy
  trail: Point[]
  seen_s: number // thời điểm của vị trí đó
}

const point = (s: Sample): Point => [s.x_m, s.y_m, s.z_m]

export function trackStates(run: Run, t_s: number): TrackState[] {
  return run.tracks.flatMap(({ id, samples }) => {
    const past = samples.filter((s) => s.t_s <= t_s)
    const current = past.at(-1)
    if (!current) return []
    const seen = past.filter((s) => !s.lost)
    const last = seen.at(-1) ?? current
    return [{ id, current, position: point(last), trail: seen.map(point), seen_s: last.t_s }]
  })
}

export function formatClock(t_s: number): string {
  const pad = (n: number) => String(Math.floor(n)).padStart(2, '0')
  return `${pad(t_s / 60)}:${pad(t_s % 60)}`
}
