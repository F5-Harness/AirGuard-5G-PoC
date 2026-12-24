import type { Run } from '../data/schema'

const M_PER_DEG_LAT = 111_320

// Đổi mét ENU sang [lon, lat] cho phần tử đặt trên bản đồ; lớp deck.gl vẽ thẳng bằng mét
export function toLonLat({ lon_deg, lat_deg }: Run['meta']['origin']) {
  const mPerDegLon = M_PER_DEG_LAT * Math.cos((lat_deg * Math.PI) / 180)
  return (x_m: number, y_m: number): [number, number] => [
    lon_deg + x_m / mPerDegLon,
    lat_deg + y_m / M_PER_DEG_LAT,
  ]
}

// Khung kinh vĩ độ bao toàn bộ dữ liệu của lần chạy, chỉ dùng để đặt góc nhìn ban đầu
export function lonLatBounds(run: Run): [[number, number], [number, number]] {
  const at = toLonLat(run.meta.origin)
  const points = [
    run.meta.gnb_m,
    ...run.meta.zones.flatMap((z) => z.polygon_m),
    ...run.tracks.flatMap((t) => t.samples.map((s) => [s.x_m, s.y_m])),
  ]
  const xs = points.map((p) => p[0])
  const ys = points.map((p) => p[1])
  return [at(Math.min(...xs), Math.min(...ys)), at(Math.max(...xs), Math.max(...ys))]
}
