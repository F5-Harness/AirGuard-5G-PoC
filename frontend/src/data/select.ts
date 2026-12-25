import type { Meta, Run, Sample } from './schema'

export type Point = [x_m: number, y_m: number, z_m: number]

export interface TrackState {
  id: string
  current: Sample // dòng mới nhất tính tới thời điểm xem
  history: Sample[] // mọi dòng tới thời điểm xem
  lost: boolean // không có dòng ở CPI đang xem
  position: Point // vị trí của dòng đó
  trail: Point[]
  seen_s: number
}

// CPI cuối cùng đã kết thúc tại t_s; -1 khi CPI đầu chưa xong
export function cpiAt({ cpi_s, n_cpi }: Meta, t_s: number): number {
  return Math.min(Math.floor(t_s / cpi_s + 1e-9), n_cpi) - 1
}

const point = (s: Sample): Point => [s.x_m, s.y_m, s.z_m]

export function trackStates(run: Run, t_s: number): TrackState[] {
  const cpi = cpiAt(run.meta, t_s)
  return run.tracks.flatMap(({ id, samples }) => {
    const past = samples.filter((s) => s.cpi <= cpi)
    const current = past.at(-1)
    if (!current) return []
    return [
      {
        id,
        current,
        history: past,
        lost: current.cpi < cpi,
        position: point(current),
        trail: past.map(point),
        seen_s: current.t_s,
      },
    ]
  })
}

export function formatClock(t_s: number): string {
  const pad = (n: number) => String(Math.floor(n)).padStart(2, '0')
  return `${pad(t_s / 60)}:${pad(t_s % 60)}`
}
