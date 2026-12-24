import type { Level } from '../../data/schema'
import type { TrackState } from '../../data/select'
import { useRunStore } from '../../data/store'
import { BUTTON, CARD, PRIMARY } from '../format'
import { isAcked, nextTarget } from './model'

// Hệ thống chỉ gợi ý; dừng bay hay không do con người quyết
const ADVICE: Record<Level, string> = {
  watch: 'tiếp tục theo dõi',
  warning: 'xác nhận và chuẩn bị báo cáo',
  danger: 'báo ngay người có thẩm quyền',
}

export function Actions({ target, states }: { target: TrackState; states: TrackState[] }) {
  const acks = useRunStore((s) => s.acks)
  const ack = useRunStore((s) => s.ack)
  const select = useRunStore((s) => s.select)
  const { id, current } = target
  const next = nextTarget(states, acks, id)
  return (
    <section className={`${CARD} p-5`}>
      <p className="font-bold">
        Đề xuất cho {id}: {ADVICE[current.level]}
      </p>
      <div className="mt-3 flex flex-wrap gap-2.5">
        <button
          type="button"
          className={PRIMARY}
          disabled={current.level === 'watch' || isAcked(target, acks)}
          onClick={() => ack(id, current.level)}
        >
          Xác nhận {id}
        </button>
        <button
          type="button"
          className={BUTTON}
          disabled={!next || next.id === id}
          onClick={() => next && select(next.id)}
        >
          Kế tiếp →
        </button>
      </div>
    </section>
  )
}
