import { expect, test } from 'vitest'
import type { Level, Sample } from '../../data/schema'
import type { TrackState } from '../../data/select'
import { groupByLevel, heading, isInside, levelEvents, markOf, nextTarget, secondsInZone } from './model'

const sample = (
  cpi: number,
  level: Level,
  distance_m = 100,
  zone_kind?: Sample['zone_kind'],
): Sample => ({
  cpi,
  t_s: cpi + 1,
  x_m: 0,
  y_m: 0,
  z_m: 80,
  vx_mps: 0,
  vy_mps: 0,
  vz_mps: 0,
  level,
  zone_id: zone_kind ?? 'Z',
  zone_kind,
  distance_m,
})

const track = (id: string, history: Sample[], lost = false): TrackState => {
  const current = history.at(-1)!
  return { id, current, history, lost, position: [0, 0, 80], trail: [], seen_s: current.t_s }
}

test.each([
  [0, 5, '↑ Bắc'],
  [5, 5, '↗ Đông Bắc'],
  [5, 0, '→ Đông'],
  [0, -5, '↓ Nam'],
  [-5, -0.1, '← Tây'],
  [-5, 5, '↖ Tây Bắc'],
  [0, 0, '—'],
])('vận tốc đông %f, bắc %f là hướng %s', (vx, vy, label) => {
  expect(heading(vx, vy)).toBe(label)
})

test('nhóm từ mức cao xuống, trong nhóm theo mã và mục mất dấu ở cuối', () => {
  const groups = groupByLevel([
    track('UAV-03', [sample(0, 'watch')]),
    track('UAV-02', [sample(0, 'danger')], true),
    track('UAV-04', [sample(0, 'danger')]),
  ])
  expect(groups.map((g) => [g.level, g.states.map((s) => s.id)])).toEqual([
    ['danger', ['UAV-04', 'UAV-02']],
    ['warning', []],
    ['watch', ['UAV-03']],
  ])
})

test('đánh dấu còn hiệu lực khi mức giữ nguyên hoặc hạ, mất hiệu lực khi mức tăng', () => {
  const marks = { 'UAV-01': { kind: 'false', level: 'warning' } } as const
  expect(markOf(track('UAV-01', [sample(0, 'warning')]), marks)).toBe('false')
  expect(markOf(track('UAV-01', [sample(0, 'watch')]), marks)).toBe('false')
  expect(markOf(track('UAV-01', [sample(0, 'danger')]), marks)).toBeUndefined()
})

test('Kế tiếp đi qua các mục tiêu chưa đánh dấu theo nguy cơ rồi quay vòng', () => {
  const states = [
    track('UAV-01', [sample(0, 'warning')]),
    track('UAV-02', [sample(0, 'danger', 0)]),
    track('UAV-03', [sample(0, 'watch')]),
    track('UAV-04', [sample(0, 'danger', 5)]),
  ]
  const next = (from: string | null) => nextTarget(states, {}, from)?.id
  expect(next(null)).toBe('UAV-02')
  expect(next('UAV-02')).toBe('UAV-04')
  expect(next('UAV-04')).toBe('UAV-01')
  expect(next('UAV-01')).toBe('UAV-02')
  expect(nextTarget(states, { 'UAV-02': { kind: 'ack', level: 'danger' } }, null)?.id).toBe('UAV-04')
  expect(nextTarget([states[2]], {}, null)).toBeUndefined()
})

test('thời gian trong vùng tính đoạn liên tục đang ở trong vùng', () => {
  const inside = [sample(0, 'danger', 0), sample(1, 'danger', 4), sample(2, 'danger', 0)]
  expect(secondsInZone(track('a', [...inside, sample(3, 'danger', 0)]), 0.32)).toBeCloseTo(0.64)
  expect(secondsInZone(track('a', [sample(0, 'danger', 3)]), 0.32)).toBeNull()
})

test('trên trần hành lang thì khoảng cách ngang bằng 0 nhưng không phải ở trong', () => {
  expect(isInside(sample(0, 'watch', 0, 'corridor'))).toBe(false)
  expect(isInside(sample(0, 'danger', 0, 'corridor'))).toBe(true)
  expect(isInside(sample(0, 'danger', 5, 'corridor'))).toBe(false)
  expect(isInside(sample(0, 'warning', 0, 'no_fly'))).toBe(true)
})

test('đổi sang vùng khác thì thời gian trong vùng tính lại từ vùng đó', () => {
  const inNoFly = [sample(0, 'warning', 0, 'no_fly'), sample(1, 'warning', 0, 'no_fly')]
  expect(secondsInZone(track('a', [...inNoFly, sample(2, 'danger', 0, 'corridor')]), 0.32)).toBeCloseTo(0.32)
  // được dự báo sẽ vào hành lang: vùng đang xét là hành lang và còn ở ngoài
  expect(secondsInZone(track('a', [...inNoFly, sample(2, 'danger', 40, 'corridor')]), 0.32)).toBeNull()
})

test('diễn biến: xuất hiện, đổi mức, mất dấu; mới nhất trước', () => {
  const events = levelEvents([
    track('UAV-01', [sample(0, 'watch'), sample(1, 'watch'), sample(2, 'danger', 0)]),
    track('UAV-02', [sample(1, 'warning')], true),
  ])
  expect(events.map((e) => [e.t_s, e.id, e.text, e.level])).toEqual([
    [3, 'UAV-01', 'vào vùng', 'danger'],
    [2, 'UAV-02', 'mất dấu', 'warning'],
    [2, 'UAV-02', 'xuất hiện', 'warning'],
    [1, 'UAV-01', 'xuất hiện', 'watch'],
  ])
})

const events = (...history: Sample[]) =>
  levelEvents([track('a', history)])
    .map((e) => [e.t_s, e.text, e.level])
    .reverse()

test('chỉ ghi vào vùng khi trước đó còn ở ngoài', () => {
  expect(events(sample(0, 'warning', 5), sample(1, 'danger', 0))).toEqual([
    [1, 'xuất hiện', 'warning'],
    [2, 'vào vùng', 'danger'],
  ])
  expect(events(sample(0, 'warning', 0), sample(1, 'danger', 0))).toEqual([
    [1, 'xuất hiện', 'warning'],
    [2, 'tăng mức', 'danger'],
  ])
})

test('từ vùng cấm bay vào hành lang ghi vào hành lang; trở ra là hạ mức, không phải vào vùng', () => {
  const inside = [
    sample(0, 'watch', 9, 'no_fly'),
    sample(1, 'warning', 0, 'no_fly'),
    sample(2, 'danger', 0, 'corridor'),
  ]
  const out = [3, 4].map((cpi) => sample(cpi, 'warning', 0, 'no_fly'))
  expect(events(...inside, ...out)).toEqual([
    [1, 'xuất hiện', 'watch'],
    [2, 'vào vùng', 'warning'],
    [3, 'vào hành lang', 'danger'],
    [4, 'hạ mức', 'warning'],
  ])
})

// sample(cpi) có t_s = cpi + 1 nên cpi lẻ cho các mốc cách nhau dưới 1 s
test('hạ mức chỉ ghi khi đã giữ 1 s, tính đến thời điểm đang xem', () => {
  const history = [sample(0, 'danger'), sample(1, 'warning'), sample(1.5, 'warning')]
  expect(events(...history)).toEqual([[1, 'xuất hiện', 'danger']])
  expect(events(...history, sample(2, 'warning'))).toEqual([
    [1, 'xuất hiện', 'danger'],
    [2, 'hạ mức', 'warning'],
  ])
})

test('xuống rồi lên lại trong 1 s thì không ghi gì; lên cao hơn thì ghi ngay', () => {
  const flicker = [sample(0, 'warning'), sample(1, 'watch'), sample(1.5, 'warning')]
  expect(events(...flicker, sample(3, 'warning'))).toEqual([[1, 'xuất hiện', 'warning']])
  expect(events(...flicker, sample(1.75, 'danger'))).toEqual([
    [1, 'xuất hiện', 'warning'],
    [2.75, 'tăng mức', 'danger'],
  ])
})

test('hạ hai bậc liên tiếp: mỗi mức được ghi khi mức đó trở xuống đã giữ 1 s', () => {
  const history = [sample(0, 'danger'), sample(1, 'warning'), sample(1.5, 'watch')]
  expect(events(...history, sample(2, 'watch'), sample(2.5, 'watch'))).toEqual([
    [1, 'xuất hiện', 'danger'],
    [2, 'hạ mức', 'warning'],
    [2.5, 'hạ mức', 'watch'],
  ])
})
