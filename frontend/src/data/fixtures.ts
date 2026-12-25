import { parseRun, SCHEMA_VERSION, type Run } from './schema'

// Dữ liệu giả để dựng giao diện khi cần nhiều mục tiêu, KHÔNG phải kết quả mô phỏng kênh.
// Đúng định dạng tệp của hợp đồng nên đi qua cùng parser với dữ liệu thật.
const HALF_X_M = 1500
const HALF_Y_M = 900
const WARN_DISTANCE_M = 600
const DURATION_S = 60

const distanceToZone = (x_m: number, y_m: number) =>
  Math.hypot(Math.max(Math.abs(x_m) - HALF_X_M, 0), Math.max(Math.abs(y_m) - HALF_Y_M, 0))

interface Flight {
  end: [number, number]
  velocity: [number, number]
  level: (t_s: number) => 'theo_doi' | 'canh_bao' | 'khan'
  lostFrom_s?: number
}

// UAV-01 bay vào vùng cấm từ phía tây: cảnh báo ở 24 s, vào vùng ở 42 s
const INTRUDER: Flight = {
  end: [-1230, -300],
  velocity: [15, 3],
  level: (t) => (t < 24 ? 'theo_doi' : t < 42 ? 'canh_bao' : 'khan'),
}

const INSIDE: [number, number][] = [
  [100, 250],
  [700, -350],
]
const NEARBY: [number, number][] = [
  [1750, 500],
  [-1800, 400],
  [300, 1150],
  [-600, -1200],
  [1700, -700],
]

function others(): Flight[] {
  const inside = INSIDE.map((end): Flight => ({ end, velocity: [-8, 4], level: () => 'khan' }))
  const nearby = NEARBY.map((end): Flight => ({ end, velocity: [5, -6], level: () => 'canh_bao' }))
  const far = Array.from({ length: 22 }, (_, i): Flight => {
    const angle = (i / 22) * 2 * Math.PI
    const radius_m = 3000 + (i % 4) * 500
    return {
      end: [radius_m * Math.cos(angle), radius_m * Math.sin(angle)],
      velocity: [-9 * Math.sin(angle), 9 * Math.cos(angle)],
      level: () => 'theo_doi',
      lostFrom_s: i === 21 ? 50 : undefined,
    }
  })
  return [...inside, ...nearby, ...far]
}

export function fixtureFiles(count: 1 | 30) {
  const flights = count === 1 ? [INTRUDER] : [INTRUDER, ...others()]
  const rows = flights.flatMap(({ end, velocity, level, lostFrom_s = Infinity }, track_id) =>
    Array.from({ length: DURATION_S }, (_, cpi) => {
      const t = cpi + 1 // cpi_s = 1 s, thời điểm ở cuối CPI
      const x = end[0] - velocity[0] * (DURATION_S - t)
      const y = end[1] - velocity[1] * (DURATION_S - t)
      const distance_m = distanceToZone(x, y)
      return {
        track: { track_id, cpi, x, y, z: 80, vx: velocity[0], vy: velocity[1], vz: 0 },
        alert: {
          cpi,
          t,
          track_id,
          level: distance_m === 0 ? 'khan' : level(t), // quy ước của fixture một lớp vùng, không phải của hợp đồng
          zone_id: 'Z-FIXTURE',
          distance_m,
        },
      }
    }).filter((row) => row.alert.t < lostFrom_s),
  )
  const [x, y] = [HALF_X_M, HALF_Y_M]
  return {
    meta: {
      schema_version: SCHEMA_VERSION,
      mock: true,
      run_id: `fixture-${count}`,
      scenario_name: `${count} UAV giả`,
      duration_s: DURATION_S,
      cpi_s: 1,
      n_cpi: DURATION_S,
      origin: { lat_deg: 10.8188, lon_deg: 106.652 }, // gốc TẠM, giống mock
      gnb_m: [0, 0, 25],
      zones: [
        {
          id: 'Z-FIXTURE',
          name: 'Vùng cấm giả lập',
          polygon_m: [
            [-x, -y],
            [x, -y],
            [x, y],
            [-x, y],
            [-x, -y],
          ],
        },
      ],
      warn_distance_m: WARN_DISTANCE_M,
      files: { tracks: 'tracks.json', alerts: 'alerts.json' },
    },
    tracks: rows.map((r) => r.track),
    alerts: rows.map((r) => r.alert),
  }
}

export function makeFixture(count: 1 | 30): Run {
  const { meta, tracks, alerts } = fixtureFiles(count)
  return parseRun(meta, tracks, alerts)
}
