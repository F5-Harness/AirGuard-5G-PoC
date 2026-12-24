import { expect, test } from 'vitest'
import type { Level } from '../data/schema'
import type { TrackState } from '../data/select'
import { clusterWatch, metersPerPixel, ringsVisible } from './cluster'

const at = (id: string, x_m: number, level: Level = 'watch', lost = false) =>
  ({ id, lost, position: [x_m, 0, 0], current: { level } }) as TrackState

test('gom các mục Theo dõi ở sát nhau, giữ nguyên phần còn lại', () => {
  const states = [at('a', 0), at('b', 30), at('c', 60), at('d', 500)]
  const { singles, clusters } = clusterWatch(states, 100, null)
  expect(clusters).toEqual([{ ids: ['a', 'b', 'c'], position: [30, 0, 0] }])
  expect(singles.map((s) => s.id)).toEqual(['d'])
})

test.each([
  ['cảnh báo', at('b', 1, 'warning')],
  ['nguy hiểm', at('b', 1, 'danger')],
  ['mất tín hiệu', at('b', 1, 'watch', true)],
  ['đang chọn', at('sel', 1)],
])('không bao giờ gom mục %s', (_, special) => {
  const { singles, clusters } = clusterWatch([at('a', 0), special], 100, 'sel')
  expect(clusters).toEqual([])
  expect(singles).toHaveLength(2)
})

test('một mét trên màn hình phụ thuộc mức zoom', () => {
  expect(metersPerPixel(0, 0)).toBeCloseTo(78271.5, 0)
  expect(metersPerPixel(12, 0)).toBeCloseTo(metersPerPixel(11, 0) / 2)
})

test('vòng tầm ẩn khi thu nhỏ bản đồ', () => {
  expect(ringsVisible(15, 10.8)).toBe(true)
  expect(ringsVisible(12, 10.8)).toBe(false)
})
