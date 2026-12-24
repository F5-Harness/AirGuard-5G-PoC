import { AlertBadge } from '../../components/AlertBadge'
import { formatClock, type TrackState } from '../../data/select'
import { useRunStore } from '../../data/store'
import { CARD, LIFT } from '../format'
import { levelEvents } from './model'

export function Events({ states }: { states: TrackState[] }) {
  const select = useRunStore((s) => s.select)
  return (
    <section aria-labelledby="events" className={`${CARD} ${LIFT} flex h-36 shrink-0 flex-col p-4`}>
      <h2 id="events" className="mb-1 font-bold">
        Diễn biến
      </h2>
      <ul className="min-h-0 flex-1 overflow-auto text-sm">
        {levelEvents(states).map((e) => (
          <li key={`${e.id}-${e.t_s}-${e.text}`} className="border-b border-line">
            <button
              type="button"
              onClick={() => select(e.id)}
              className="flex w-full cursor-pointer items-center justify-between gap-3 py-1 text-left"
            >
              <span>
                <span className="font-mono">{formatClock(e.t_s)}</span> {e.id} {e.text}
              </span>
              <AlertBadge level={e.level} />
            </button>
          </li>
        ))}
      </ul>
    </section>
  )
}
