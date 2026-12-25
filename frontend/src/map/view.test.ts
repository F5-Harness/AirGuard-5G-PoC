import { WebMercatorViewport } from '@deck.gl/core'
import { expect, test } from 'vitest'
import { makeFixture } from '../data/fixtures'
import { lonLatBounds, M_PER_DEG_LAT, toLonLat } from './view'

test('khung nhìn bao cả vùng cấm, gNB và mọi quỹ đạo', () => {
  const run = makeFixture(1)
  const [[west, south], [east, north]] = lonLatBounds(run)
  const { lon_deg, lat_deg } = run.meta.origin
  const mPerDegLon = M_PER_DEG_LAT * Math.cos((lat_deg * Math.PI) / 180)
  // UAV-01 xuất phát xa nhất về phía tây, vùng cấm rộng ±1500 × ±900 m
  expect((west - lon_deg) * mPerDegLon).toBeCloseTo(run.tracks[0].samples[0].x_m, 3)
  expect((east - lon_deg) * mPerDegLon).toBeCloseTo(1500, 3)
  expect((south - lat_deg) * M_PER_DEG_LAT).toBeCloseTo(-900, 3)
  expect((north - lat_deg) * M_PER_DEG_LAT).toBeCloseTo(900, 3)
})

test('phần tử HTML trên bản đồ trùng chỗ với lớp deck.gl, lệch dưới 0,5 m ở cự ly 1,5 km', () => {
  const { origin } = makeFixture(1).meta
  const { lon_deg, lat_deg } = origin
  const viewport = new WebMercatorViewport({ longitude: lon_deg, latitude: lat_deg, zoom: 14 })
  const mPerDegLon = 111_194 * Math.cos((lat_deg * Math.PI) / 180) // chỉ để đổi độ lệch ra mét
  for (const [x, y] of [[1500, 0], [0, 1500], [-1500, 0], [0, -1500]]) {
    const deck = viewport.addMetersToLngLat([lon_deg, lat_deg], [x, y])
    const html = toLonLat(origin)(x, y)
    const off_m = Math.hypot((html[0] - deck[0]) * mPerDegLon, (html[1] - deck[1]) * 111_194)
    expect(off_m, `lệch tại (${x}, ${y}) m`).toBeLessThan(0.5)
  }
})
