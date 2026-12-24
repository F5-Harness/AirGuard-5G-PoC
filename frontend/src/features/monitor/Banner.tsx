import { LEVEL_INFO } from '../../components/levels'
import type { TrackState } from '../../data/select'
import { useRunStore } from '../../data/store'
import { meters } from '../format'
import { byRisk, markOf, needsAck } from './model'

export function Banner({ states }: { states: TrackState[] }) {
  const marks = useRunStore((s) => s.marks)
  const live = states.filter((s) => !s.lost)
  const level = (['danger', 'warning'] as const).find((l) =>
    live.some((s) => s.current.level === l),
  )
  const group = live.filter((s) => s.current.level === level).sort(byRisk)
  const first =
    group.find((s) => needsAck(s, marks)) ?? group.find((s) => markOf(s, marks) !== 'false')
  // mục tiêu đang cảnh báo mà mất tín hiệu thì không được biến khỏi banner
  const lost = states.filter((s) => s.lost && s.current.level !== 'watch')
  const tone = level ?? (lost.length > 0 ? 'danger' : 'watch')

  const title = level
    ? `${group.length} UAV ${LEVEL_INFO[level].label.toLowerCase()}`
    : lost.length > 0
      ? 'Mất tín hiệu mục tiêu đang cảnh báo'
      : 'Không có cảnh báo'

  const where =
    first &&
    (first.current.distance_m === 0
      ? 'đã vào vùng cấm'
      : `cách vùng cấm ${meters(first.current.distance_m)}`)

  return (
    <section
      role="status"
      className={`pointer-events-auto animate-rise rounded-card border px-5 py-4 backdrop-blur motion-reduce:animate-none ${LEVEL_INFO[tone].colors} ${tone === 'watch' ? 'border-line' : 'border-current'} ${tone === 'danger' ? 'shadow-glow' : 'shadow-card'}`}
    >
      <p className="text-3xl font-extrabold uppercase">
        <span className={tone === 'watch' ? '' : 'animate-pulse motion-reduce:animate-none'}>
          {LEVEL_INFO[tone].symbol}
        </span>{' '}
        {title}
      </p>
      <p className="mt-1 text-sm text-ink">
        {first
          ? `Ưu tiên: ${first.id} ${where}${group.length > 1 ? ` · còn ${group.length - 1} mục tiêu khác` : ''}`
          : group.length > 0
            ? 'Các mục tiêu này đã được đánh dấu báo giả'
            : `Đang theo dõi ${live.length} mục tiêu`}
      </p>
      {lost.map((s) => (
        <p key={s.id} className="mt-1 text-sm text-ink">
          {s.id} mất tín hiệu khi đang {LEVEL_INFO[s.current.level].label}
        </p>
      ))}
    </section>
  )
}
