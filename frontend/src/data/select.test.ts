import { expect, test } from 'vitest'
import { makeFixture } from './fixtures'
import type { Run } from './schema'
import { cpiAt, formatClock, trackStates } from './select'

test('dòng của CPI k hiện ra khi CPI đó kết thúc, không sớm hơn', () => {
  const { meta } = makeFixture(1)
  const at = (t_s: number) => cpiAt({ ...meta, cpi_s: 0.32, n_cpi: 187 }, t_s)
  expect(at(0)).toBe(-1)
  expect(at(0.319)).toBe(-1)
  expect(at(6.72)).toBe(20)
  expect(at(60)).toBe(186)
})

test('trả vị trí tại thời điểm xem và vệt bay tới lúc đó', () => {
  const [uav] = trackStates(makeFixture(1), 10)
  expect(uav.current.t_s).toBe(10)
  expect(uav.lost).toBe(false)
  expect(uav.trail).toHaveLength(10)
  expect(uav.position).toEqual(uav.trail.at(-1))
})

test('track chưa xuất hiện thì chưa có trong danh sách', () => {
  expect(trackStates(makeFixture(1), 0)).toEqual([])
})

test('không còn dòng ở CPI đang xem thì là mất tín hiệu, giữ vị trí và thời điểm cuối', () => {
  const run = makeFixture(30)
  const [lost, ...others] = trackStates(run, 60).filter((s) => s.lost)
  expect(others).toEqual([])
  expect(lost.id).toBe('UAV-30')
  expect(lost.seen_s).toBe(49)
  expect(lost.position).toEqual(lost.trail.at(-1))
})

test('bắt lại mục tiêu là track mới, không nối vào track cũ', () => {
  const one = makeFixture(1)
  const [{ samples }] = one.tracks
  const run: Run = {
    meta: one.meta,
    tracks: [
      { id: 'UAV-01', samples: samples.slice(0, 10) },
      { id: 'UAV-02', samples: samples.slice(15) },
    ],
  }
  const [old, fresh] = trackStates(run, 30)
  expect(old).toMatchObject({ lost: true, seen_s: 10 })
  expect(old.trail).toHaveLength(10)
  expect(fresh).toMatchObject({ lost: false })
  expect(fresh.trail).toHaveLength(15)
})

test('đồng hồ phút:giây', () => {
  expect(formatClock(65)).toBe('01:05')
})
