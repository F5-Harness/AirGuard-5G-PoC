import { expect, test } from 'vitest'
import { makeFixture } from './fixtures'
import { formatClock, trackStates } from './select'

test('trả vị trí tại thời điểm xem và vệt bay tới lúc đó', () => {
  const [uav] = trackStates(makeFixture(1), 10)
  expect(uav.current.t_s).toBe(10)
  expect(uav.trail).toHaveLength(11)
  expect(uav.position).toEqual(uav.trail.at(-1))
})

test('mục tiêu chưa xuất hiện thì chưa có trong danh sách', () => {
  expect(trackStates(makeFixture(1), -1)).toEqual([])
})

test('mất tín hiệu thì giữ vị trí cuối còn thấy và thời điểm đó', () => {
  const run = makeFixture(30)
  const lost = trackStates(run, 60).find((s) => s.current.lost)!
  const samples = run.tracks.find((t) => t.id === lost.id)!.samples
  const lastSeen = samples.filter((s) => !s.lost).at(-1)!
  expect(lost.seen_s).toBe(lastSeen.t_s)
  expect(lost.position).toEqual([lastSeen.x_m, lastSeen.y_m, lastSeen.z_m])
})

test('đồng hồ phút:giây', () => {
  expect(formatClock(65)).toBe('01:05')
})
