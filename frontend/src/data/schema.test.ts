import { expect, test } from 'vitest'
import { makeFixture } from './fixtures'
import { Run } from './schema'

const valid = () => structuredClone(makeFixture(1))

test.each([1, 30] as const)('fixture %i UAV đúng schema', (count) => {
  expect(Run.parse(makeFixture(count)).tracks).toHaveLength(count)
})

test('zone được phép là null', () => {
  expect(Run.safeParse({ ...valid(), zone: null }).success).toBe(true)
})

test.each([
  ['thiếu trường', (r: any) => delete r.tracks[0].samples[0].x_m],
  ['sai kiểu', (r: any) => (r.tracks[0].samples[0].x_m = '1')],
  ['sai schema_version', (r: any) => (r.schema_version = 2)],
  ['mức cảnh báo lạ', (r: any) => (r.tracks[0].samples[0].level = 'khan')],
  ['thời gian không tăng dần', (r: any) => (r.tracks[0].samples[1].t_s = 0)],
  ['trùng mã mục tiêu', (r: any) => r.tracks.push(r.tracks[0])],
  ['mục tiêu không có mẫu', (r: any) => (r.tracks[0].samples = [])],
  ['dữ liệu không ghi là mô phỏng', (r: any) => (r.simulated = false)],
])('từ chối dữ liệu %s', (_, breakIt) => {
  const run = valid()
  breakIt(run)
  expect(Run.safeParse(run).success).toBe(false)
})
