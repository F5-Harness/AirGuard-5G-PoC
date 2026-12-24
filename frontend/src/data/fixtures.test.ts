import { expect, test } from 'vitest'
import { makeFixture } from './fixtures'

test('fixture 30 UAV lúc bắt đầu mất tín hiệu một UAV, cuối có 3 nguy hiểm, 5 cảnh báo', () => {
  const run = makeFixture(30)
  const last = run.tracks.map((t) => t.samples.at(-1)!)
  expect(last.filter((s) => s.level === 'danger')).toHaveLength(3)
  expect(last.filter((s) => s.level === 'warning')).toHaveLength(5)
  expect(last.filter((s) => s.level === 'watch')).toHaveLength(22)
  expect(last.filter((s) => s.cpi < run.meta.n_cpi - 1)).toHaveLength(1)
})

test('UAV-01 đổi sang cảnh báo ở giây 24 và vào vùng cấm ở giây 42', () => {
  const { samples } = makeFixture(1).tracks[0]
  const firstAt = (level: string) => samples.find((s) => s.level === level)!.t_s
  expect(firstAt('warning')).toBe(24)
  expect(firstAt('danger')).toBe(42)
  expect(samples.find((s) => s.t_s === 42)!.distance_m).toBe(0)
  expect(samples.find((s) => s.t_s === 24)!.distance_m).toBeCloseTo(270, 6)
})
