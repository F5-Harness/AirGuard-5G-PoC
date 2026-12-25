import { LEVEL_DOWN_HOLD_S } from '../../config'
import { LEVELS, type Level, type Sample } from '../../data/schema'
import type { TrackState } from '../../data/select'

// Suy ra những gì màn Giám sát hiển thị từ dữ liệu của Python. Không tự tính mức cảnh báo.
const rank = (level: Level) => LEVELS.indexOf(level)

// Người trực đánh dấu; chỉ lưu trong phiên, không đổi mức của Python
export type Mark = { kind: 'ack' | 'false'; level: Level }
export type Marks = Readonly<Record<string, Mark>>

// Đánh dấu chỉ áp cho mức lúc bấm trở xuống: mức tăng thì phải xem lại
export function markOf(s: TrackState, marks: Marks): Mark['kind'] | undefined {
  const mark = marks[s.id]
  return mark && rank(mark.level) >= rank(s.current.level) ? mark.kind : undefined
}

export const needsAck = (s: TrackState, marks: Marks) =>
  s.current.level !== 'watch' && !markOf(s, marks)

// Mức cao trước, đang thấy trước, gần vùng trước
export const byRisk = (a: TrackState, b: TrackState) =>
  rank(b.current.level) - rank(a.current.level) ||
  Number(a.lost) - Number(b.lost) ||
  a.current.distance_m - b.current.distance_m ||
  a.id.localeCompare(b.id)

export function nextTarget(states: TrackState[], marks: Marks, selectedId: string | null) {
  const pending = states.filter((s) => needsAck(s, marks)).sort(byRisk)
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

// Tên vùng quyết định mức, dùng trong câu
export const zoneLabel = ({ zone_kind }: Sample) =>
  zone_kind === 'corridor'
    ? 'hành lang cất hạ cánh'
    : zone_kind === 'no_fly'
      ? 'vùng cấm bay'
      : 'vùng cấm'

// `distance_m` chỉ tính theo phương ngang. Hành lang là khối 3D nên khoảng cách 0 mà mức
// chưa phải Khẩn nghĩa là UAV đang ở trên trần, không phải ở trong.
export const isInside = (s: Sample) =>
  s.distance_m === 0 && (s.zone_kind !== 'corridor' || s.level === 'danger')

// Thời gian liên tục ở trong vùng đang quyết định mức
export function secondsInZone({ history, current }: TrackState, cpi_s: number): number | null {
  const lastOutside = history.findLastIndex((s) => !isInside(s) || s.zone_id !== current.zone_id)
  const inside = history.length - 1 - lastOutside
  return inside === 0 ? null : inside * cpi_s
}

export interface LevelEvent {
  t_s: number
  id: string
  level: Level
  text: string
}

// Chống nhấp nháy trong Diễn biến: lên mức thì ghi ngay, xuống mức chỉ ghi khi đã giữ
// LEVEL_DOWN_HOLD_S. Banner, bản đồ, danh sách vẫn hiện đúng mức Python ghi.
function levelChanges(id: string, history: Sample[]): LevelEvent[] {
  const events: LevelEvent[] = []
  let logged: Level | undefined
  let below: number[] = [] // các dòng liên tiếp thấp hơn mức đang ghi (chỉ số trong history)

  const log = (i: number, level: Level) => {
    const s = history[i]
    const previous = history[i - 1]
    const entered = isInside(s) && !(previous && isInside(previous) && previous.zone_id === s.zone_id)
    const text = !logged
      ? 'xuất hiện'
      : rank(level) < rank(logged)
        ? 'hạ mức'
        : !entered
          ? 'tăng mức'
          : s.zone_kind === 'corridor'
            ? 'vào hành lang'
            : 'vào vùng'
    events.push({ t_s: s.t_s, id, level, text })
    logged = level
  }

  history.forEach((s, i) => {
    if (!logged || rank(s.level) > rank(logged)) {
      log(i, s.level)
      below = []
    } else if (s.level === logged) {
      below = []
    } else {
      below.push(i)
      const from_s = s.t_s - LEVEL_DOWN_HOLD_S + 1e-9 // sai số cộng số thực
      // dòng đang có hiệu lực ở đầu cửa sổ giữ; -1 là chưa giữ đủ lâu
      const start = below.findLastIndex((j) => history[j].t_s <= from_s)
      if (start < 0) return
      const held = Math.max(...below.slice(start).map((j) => rank(history[j].level)))
      // mức mới tính từ lúc dữ liệu bắt đầu ở mức đó trở xuống
      const since = below.findLastIndex((j) => rank(history[j].level) > held) + 1
      log(below[since], LEVELS[held])
      below = below.slice(since).filter((_, k, rest) =>
        rest.slice(k).every((j) => rank(history[j].level) < held),
      )
    }
  })
  return events
}

export function levelEvents(states: TrackState[]): LevelEvent[] {
  return states
    .flatMap(({ id, history, lost, current }) => {
      const changes = levelChanges(id, history)
      if (lost) {
        changes.push({ t_s: current.t_s, id, level: current.level, text: 'mất dấu' })
      }
      return changes
    })
    .reverse()
    .sort((a, b) => b.t_s - a.t_s)
}
