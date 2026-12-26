import { expect, test } from 'vitest'
import { parseSignal } from '../../data/signal'
import { signalFiles } from '../../data/signalFixture'
import { level, peak, place } from './model'

const { meta, raw, svd, detections } = signalFiles()
const [frame] = parseSignal(meta, raw, svd, detections).frames

test('đỉnh mạnh nhất: trước SVD là nền tĩnh, sau SVD là mục tiêu', () => {
  expect(peak(frame.raw)).toEqual({ doppler_hz: 0, range_m: 0, power_db: 45 })
  expect(peak(frame.svd)).toEqual({ doppler_hz: 100, range_m: 200, power_db: 15 })
})

test('thang màu chung kẹp ở hai đầu', () => {
  expect([-50, 0, 15, 30, 45].map((db) => level(db, [0, 30]))).toEqual([0, 0, 0.5, 1, 1])
})

test('đặt dấu đúng tâm ô: Doppler sang phải, quãng đường lên trên', () => {
  // cột 4/4, hàng trên cùng 3/3
  expect(place(frame.svd, 100, 200)?.left).toBeCloseTo(0.875)
  expect(place(frame.svd, 100, 200)?.top).toBeCloseTo(1 / 6)
  expect(place(frame.svd, -200, 0)?.left).toBeCloseTo(0.125)
  expect(place(frame.svd, -200, 0)?.top).toBeCloseTo(5 / 6)
})

test('ngoài trục quãng đường thì không có chỗ đặt, không ép vào mép', () => {
  expect(place(frame.svd, 0, 400)).toBeNull()
})
