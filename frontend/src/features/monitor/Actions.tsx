import type { Level } from '../../data/schema'
import type { TrackState } from '../../data/select'
import { useRunStore } from '../../data/store'
import { BUTTON, CARD, LIFT, PRIMARY } from '../format'
import { markOf, nextTarget } from './model'

// Hệ thống chỉ gợi ý; dừng bay hay không do con người quyết
const ADVICE: Record<Level, string> = {
  watch: 'tiếp tục theo dõi',
  warning: 'xác nhận và chuẩn bị báo cáo',
  danger: 'báo ngay người có thẩm quyền theo quy trình QĐ 824/QĐ-CHK',
}

export function Actions({ target, states }: { target: TrackState; states: TrackState[] }) {
  const marks = useRunStore((s) => s.marks)
  const mark = useRunStore((s) => s.mark)
  const unmark = useRunStore((s) => s.unmark)
  const select = useRunStore((s) => s.select)
  const { id, current } = target
  const next = nextTarget(states, marks, id)
  const kind = markOf(target, marks)
  const quiet = current.level === 'watch'
  return (
    <section className={`${CARD} ${LIFT} p-5`}>
      <p className="font-bold">
        Đề xuất cho {id}: {ADVICE[current.level]}
      </p>
      <div className="mt-3 flex flex-wrap gap-2.5">
        <button
          type="button"
          className={PRIMARY}
          disabled={quiet || kind === 'ack'}
          onClick={() => mark(id, { kind: 'ack', level: current.level })}
        >
          Xác nhận {id}
        </button>
        <button
          type="button"
          className={BUTTON}
          disabled={quiet}
          onClick={() =>
            kind === 'false' ? unmark(id) : mark(id, { kind: 'false', level: current.level })
          }
        >
          {kind === 'false' ? 'Bỏ báo giả' : 'Báo giả'}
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
      <p className="mt-3 text-xs text-muted">
        PoC chỉ phát hiện, cảnh báo, ghi nhận. Xác minh và tạm dừng khai thác: ngoài phạm vi.
      </p>
    </section>
  )
}
