import { expect, test } from 'vitest'
import { makeFixture } from './fixtures'

test('fixture 30 UAV kết thúc với 3 nguy hiểm, 5 cảnh báo, 22 theo dõi', () => {
  const levels = makeFixture(30).tracks.map((t) => t.samples.at(-1)!.level)
  expect(levels.filter((l) => l === 'danger')).toHaveLength(3)
  expect(levels.filter((l) => l === 'warning')).toHaveLength(5)
  expect(levels.filter((l) => l === 'watch')).toHaveLength(22)
})

test('UAV-01 đổi sang cảnh báo ở giây 24 và vào vùng cấm ở giây 42', () => {
  const { samples } = makeFixture(1).tracks[0]
  const firstAt = (level: string) => samples.find((s) => s.level === level)!.t_s
  expect(firstAt('warning')).toBe(24)
  expect(firstAt('danger')).toBe(42)
  expect(samples.find((s) => s.t_s === 42)!.distance_to_zone_m).toBe(0)
  expect(samples.find((s) => s.t_s === 24)!.distance_to_zone_m).toBeCloseTo(270, 6)
})

test('fixture không tự vẽ đường băng giả đè lên đường băng thật của bản đồ nền', () => {
  const kinds = makeFixture(30).zone!.features.map((f) => f.properties.kind)
  expect(kinds).toEqual(['zone'])
})
