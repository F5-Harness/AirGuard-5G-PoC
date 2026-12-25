import { useEffect, useRef, useState } from 'react'
import { AlertBadge } from '../../components/AlertBadge'
import { LEVEL_INFO } from '../../components/levels'
import type { Level } from '../../data/schema'
import type { TrackState } from '../../data/select'
import { useRunStore } from '../../data/store'
import { CARD, meters } from '../format'
import { groupByLevel, markOf, type Marks } from '../monitor/model'

function status(s: TrackState, marks: Marks) {
  if (s.lost) return 'Mất dấu'
  const kind = markOf(s, marks)
  if (kind) return kind === 'ack' ? 'Đã xác nhận' : 'Báo giả'
  return s.current.level === 'watch' ? '—' : 'Chưa xác nhận'
}

export function TargetList({ states }: { states: TrackState[] }) {
  const [filter, setFilter] = useState<Level | 'all'>('all')
  const selectedId = useRunStore((s) => s.selectedId)
  const select = useRunStore((s) => s.select)
  const marks = useRunStore((s) => s.marks)
  const selectedRow = useRef<HTMLTableRowElement>(null)
  const groups = groupByLevel(states)
  const scroller = useRef<HTMLDivElement>(null)
  const seenAlerts = useRef(new Set<string>())
  const [hasNew, setHasNew] = useState(false)

  // cảnh báo mới xuất hiện khi người trực đang cuộn xuống thì báo, không tự kéo danh sách
  useEffect(() => {
    const keys = states
      .filter((s) => s.current.level !== 'watch' && !s.lost)
      .map((s) => `${s.id}:${s.current.level}`)
    const fresh = keys.some((key) => !seenAlerts.current.has(key))
    keys.forEach((key) => seenAlerts.current.add(key))
    if (fresh && (scroller.current?.scrollTop ?? 0) > 0) setHasNew(true)
  }, [states])

  // chọn trên bản đồ thì cuộn danh sách tới hàng đó
  useEffect(() => {
    selectedRow.current?.scrollIntoView?.({ block: 'nearest' })
  }, [selectedId])

  const chips = [
    { key: 'all' as const, count: states.length, label: 'Tất cả', colors: '' },
    ...groups.map((g) => ({
      key: g.level,
      count: g.states.length,
      label: `${LEVEL_INFO[g.level].symbol} ${LEVEL_INFO[g.level].label}`,
      colors: LEVEL_INFO[g.level].colors,
    })),
  ]

  return (
    <section aria-labelledby="targets" className={`${CARD} flex min-h-0 flex-1 flex-col p-4`}>
      <h2 id="targets" className="mb-3 font-bold">
        Mục tiêu · xếp theo nguy cơ
      </h2>
      <div className="mb-3 flex gap-1.5">
        {chips.map((chip) => (
          <button
            key={chip.key}
            type="button"
            aria-pressed={filter === chip.key}
            onClick={() => setFilter(chip.key)}
            className={`flex-1 cursor-pointer rounded-xl border border-line px-1 py-1.5 text-[11px] leading-tight aria-pressed:border-accent aria-pressed:ring-1 aria-pressed:ring-accent ${chip.colors}`}
          >
            <b className="block text-lg">{chip.count}</b>
            {chip.label}
          </button>
        ))}
      </div>

      <div className="relative flex min-h-0 flex-1 flex-col">
      <div
        ref={scroller}
        role="region"
        aria-label="Danh sách cuộn"
        tabIndex={0}
        onScroll={(e) => e.currentTarget.scrollTop === 0 && setHasNew(false)}
        className="min-h-0 flex-1 overflow-auto"
      >
        <table className="w-full border-collapse text-left text-xs whitespace-nowrap">
          <thead className="sticky top-0 z-10 bg-surface text-muted">
            <tr className="border-b-2 border-accent">
              <th className="px-2 py-1.5">Mã UAV</th>
              <th>Mức cảnh báo</th>
              <th>
                Cách vùng/
                <br />
                hành lang
              </th>
              <th>Trạng thái</th>
            </tr>
          </thead>
          {groups
            .filter((g) => g.states.length > 0 && (filter === 'all' || filter === g.level))
            .map(({ level, states }) => {
              const { symbol, label, colors } = LEVEL_INFO[level]
              return (
                <tbody key={level}>
                  <tr>
                    <th
                      colSpan={4}
                      scope="rowgroup"
                      className={`sticky top-8 px-2 py-1.5 ${colors}`}
                    >
                      {symbol} {label} · {states.length}
                    </th>
                  </tr>
                  {states.map((s) => (
                    <tr
                      key={s.id}
                      ref={s.id === selectedId ? selectedRow : null}
                      aria-selected={s.id === selectedId}
                      onClick={() => select(s.id)}
                      className="h-10 scroll-mt-16 cursor-pointer border-b border-line aria-selected:bg-accent/15 aria-selected:outline aria-selected:outline-accent"
                    >
                      <td className="px-2 font-mono font-bold">
                        <button type="button" className="cursor-pointer">
                          {s.id}
                        </button>
                      </td>
                      <td>
                        <AlertBadge level={level} />
                      </td>
                      <td>{meters(s.current.distance_m)}</td>
                      <td>{status(s, marks)}</td>
                    </tr>
                  ))}
                </tbody>
              )
            })}
        </table>
      </div>
      {hasNew && (
        <button
          type="button"
          onClick={() => {
            if (scroller.current) scroller.current.scrollTop = 0
            setHasNew(false)
          }}
          className="absolute bottom-2 left-1/2 min-h-11 -translate-x-1/2 cursor-pointer rounded-full bg-accent px-4 text-xs font-bold whitespace-nowrap text-on-accent shadow-card"
        >
          ▲ Có cảnh báo mới · về đầu
        </button>
      )}
      </div>
    </section>
  )
}
