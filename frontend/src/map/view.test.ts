import { expect, test } from 'vitest'
import { makeFixture } from '../data/fixtures'
import { lonLatBounds } from './view'

test('khung nhìn bao cả vùng cấm, gNB và mọi quỹ đạo', () => {
  const run = makeFixture(1)
  const [[west, south], [east, north]] = lonLatBounds(run)
  const { lon_deg, lat_deg } = run.meta.origin
  const mPerDegLon = 111_320 * Math.cos((lat_deg * Math.PI) / 180)
  // UAV-01 xuất phát xa nhất về phía tây, vùng cấm rộng ±1500 × ±900 m
  expect((west - lon_deg) * mPerDegLon).toBeCloseTo(run.tracks[0].samples[0].x_m, 3)
  expect((east - lon_deg) * mPerDegLon).toBeCloseTo(1500, 3)
  expect((south - lat_deg) * 111_320).toBeCloseTo(-900, 3)
  expect((north - lat_deg) * 111_320).toBeCloseTo(900, 3)
})
