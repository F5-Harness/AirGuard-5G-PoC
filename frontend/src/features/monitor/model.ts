import { LEVELS, type Level } from '../../data/schema'
import type { TrackState } from '../../data/select'

// Suy ra những gì màn Giám sát hiển thị từ dữ liệu của Python. Không tự tính mức cảnh báo.
const rank = (level: Level) => LEVELS.indexOf(level)

export type Acks = Record<string, Level> // mã mục tiêu -> mức lúc bấm Xác nhận

export const isAcked = (s: TrackState, acks: Acks) =>
  s.id in acks && rank(acks[s.id]) >= rank(s.current.level)

export const needsAck = (s: TrackState, acks: Acks) =>
  s.current.level !== 'watch' && !isAcked(s, acks)

// Mức cao trước, đang thấy trước, gần vùng trước
export const byRisk = (a: TrackState, b: TrackState) =>
  rank(b.current.level) - rank(a.current.level) ||
  Number(a.lost) - Number(b.lost) ||
  a.current.distance_m - b.current.distance_m ||
  a.id.localeCompare(b.id)

export function nextTarget(states: TrackState[], acks: Acks, selectedId: string | null) {
  const pending = states.filter((s) => needsAck(s, acks)).sort(byRisk)
  const at = pending.findIndex((s) => s.id === selectedId)
  return pending[(at + 1) % pending.length]
}

// Trong nhóm xếp theo mã để hàng không nhảy chỗ khi khoảng cách đổi
export function groupByLevel(states: TrackState[]) {
  return [...LEVELS].reverse().map((level) => ({
    level,
    states: states
      .filter((s) => s.current.level === level)
      .sort((a, b) => Number(a.lost) - Number(b.lost) || a.id.localeCompare(b.id)),
  }))
}

const HEADINGS = [
  '↑ Bắc',
  '↗ Đông Bắc',
  '→ Đông',
  '↘ Đông Nam',
  '↓ Nam',
  '↙ Tây Nam',
  '← Tây',
  '↖ Tây Bắc',
]

export function heading(vx_mps: number, vy_mps: number): string {
  if (vx_mps === 0 && vy_mps === 0) return '—'
  const fromNorth = Math.atan2(vx_mps, vy_mps) // chiều kim đồng hồ
  return HEADINGS[(Math.round(fromNorth / (Math.PI / 4)) + 8) % 8]
}

export function secondsInZone({ history }: TrackState, cpi_s: number): number | null {
  const lastOutside = history.findLastIndex((s) => s.distance_m > 0)
  const inside = history.length - 1 - lastOutside
  return inside === 0 ? null : inside * cpi_s
}

export interface LevelEvent {
  t_s: number
  id: string
  level: Level
  text: string
}

export function levelEvents(states: TrackState[]): LevelEvent[] {
  return states
    .flatMap(({ id, history, lost, current }) => {
      const changes = history.flatMap((s, i): LevelEvent[] => {
        const previous = history[i - 1]
        if (previous?.level === s.level) return []
        const text = !previous
          ? 'xuất hiện'
          : s.distance_m === 0
            ? 'vào vùng'
            : rank(s.level) > rank(previous.level)
              ? 'tăng mức'
              : 'hạ mức'
        return [{ t_s: s.t_s, id, level: s.level, text }]
      })
      if (lost) {
        changes.push({ t_s: current.t_s, id, level: current.level, text: 'mất tín hiệu' })
      }
      return changes
    })
    .reverse()
    .sort((a, b) => b.t_s - a.t_s)
}
