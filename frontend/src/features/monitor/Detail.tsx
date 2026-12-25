import { formatClock, type TrackState } from '../../data/select'
import { CARD, LIFT, meters } from '../format'
import { heading, secondsInZone, zoneLabel } from './model'

export function Detail({ target, cpi_s }: { target: TrackState | undefined; cpi_s: number }) {
  if (!target) {
    return (
      <section className={`${CARD} p-5 text-sm text-muted`}>
        Chọn một mục tiêu trên bản đồ hoặc trong danh sách.
      </section>
    )
  }
  const { id, current, lost, seen_s } = target
  const inZone_s = secondsInZone(target, cpi_s)
  const rows = [
    ['Hướng bay', heading(current.vx_mps, current.vy_mps)],
    ['Độ cao', meters(current.z_m)],
    ['Tốc độ', `${Math.hypot(current.vx_mps, current.vy_mps).toFixed(1)} m/s`],
    [current.zone_kind === 'corridor' ? 'Trong hành lang' : 'Trong vùng', inZone_s === null ? '—' : `${inZone_s.toFixed(1)} s`],
  ]
  return (
    <section aria-labelledby="detail" className={`${CARD} ${LIFT} min-h-0 overflow-auto p-5`}>
      <h2 id="detail" className="mb-2 font-bold">
        {id} đang chọn
      </h2>
      {lost && (
        <p className="mb-2 text-sm font-bold text-warning-ink">
          Mất dấu từ {formatClock(seen_s)}. Số liệu là lần cuối còn thấy.
        </p>
      )}
      <p className="text-sm">Cách {zoneLabel(current)}</p>
      <p className="font-mono text-5xl font-bold text-accent">{meters(current.distance_m)}</p>
      <dl>
        {rows.map(([name, value]) => (
          <div key={name} className="flex justify-between border-b border-line py-2.5 text-sm">
            <dt>{name}</dt>
            <dd className="font-mono font-bold">{value}</dd>
          </div>
        ))}
      </dl>
    </section>
  )
}
