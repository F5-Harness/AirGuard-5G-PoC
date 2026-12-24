import type { Level, Run, Sample } from './schema'

// Dữ liệu giả để dựng giao diện, KHÔNG phải kết quả mô phỏng kênh.
// Toạ độ gốc và vùng cấm là TẠM, chờ #11 và #28.
const ORIGIN = { lat_deg: 10.8188, lon_deg: 106.6519 }
const HALF_X_M = 1500
const HALF_Y_M = 900
const DURATION_S = 60

function toLonLat(x_m: number, y_m: number): [number, number] {
  const perDegLat = 111_320
  const perDegLon = perDegLat * Math.cos((ORIGIN.lat_deg * Math.PI) / 180)
  return [ORIGIN.lon_deg + x_m / perDegLon, ORIGIN.lat_deg + y_m / perDegLat]
}

const distanceToZone = (x_m: number, y_m: number) =>
  Math.hypot(Math.max(Math.abs(x_m) - HALF_X_M, 0), Math.max(Math.abs(y_m) - HALF_Y_M, 0))

interface Flight {
  end: [number, number]
  velocity: [number, number]
  level: (t_s: number) => Level
  lostFrom_s?: number
}

function samples({ end, velocity, level, lostFrom_s = Infinity }: Flight): Sample[] {
  return Array.from({ length: DURATION_S + 1 }, (_, t_s) => {
    const x_m = end[0] - velocity[0] * (DURATION_S - t_s)
    const y_m = end[1] - velocity[1] * (DURATION_S - t_s)
    return {
      t_s,
      x_m,
      y_m,
      z_m: 80,
      vx_mps: velocity[0],
      vy_mps: velocity[1],
      vz_mps: 0,
      level: level(t_s),
      distance_to_zone_m: distanceToZone(x_m, y_m),
      lost: t_s >= lostFrom_s,
    }
  })
}

// UAV-01 bay vào vùng cấm từ phía tây: cảnh báo ở 24 s, vào vùng ở 42 s
const INTRUDER: Flight = {
  end: [-1230, -300],
  velocity: [15, 3],
  level: (t) => (t < 24 ? 'watch' : t < 42 ? 'warning' : 'danger'),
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
  const inside = INSIDE.map((end): Flight => ({ end, velocity: [-8, 4], level: () => 'danger' }))
  const nearby = NEARBY.map((end): Flight => ({ end, velocity: [5, -6], level: () => 'warning' }))
  const far = Array.from({ length: 22 }, (_, i): Flight => {
    const angle = (i / 22) * 2 * Math.PI
    const radius_m = 3000 + (i % 4) * 500
    return {
      end: [radius_m * Math.cos(angle), radius_m * Math.sin(angle)],
      velocity: [-9 * Math.sin(angle), 9 * Math.cos(angle)],
      level: () => 'watch',
      lostFrom_s: i === 21 ? 50 : undefined,
    }
  })
  return [...inside, ...nearby, ...far]
}

function zone(): NonNullable<Run['zone']> {
  const [x, y] = [HALF_X_M, HALF_Y_M]
  const ring = [
    [-x, -y],
    [x, -y],
    [x, y],
    [-x, y],
    [-x, -y],
  ].map(([px, py]) => toLonLat(px, py))
  return {
    type: 'FeatureCollection',
    features: [
      {
        type: 'Feature',
        properties: { kind: 'zone' },
        geometry: { type: 'Polygon', coordinates: [ring] },
      },
    ],
  }
}

export function makeFixture(count: 1 | 30): Run {
  const flights = count === 1 ? [INTRUDER] : [INTRUDER, ...others()]
  return {
    schema_version: 1,
    simulated: true,
    scenario: { id: 'fixture', description: `${count} UAV giả`, duration_s: DURATION_S },
    origin: ORIGIN,
    zone: zone(),
    zone_provisional: true,
    tracks: flights.map((flight, i) => ({
      id: `UAV-${String(i + 1).padStart(2, '0')}`,
      samples: samples(flight),
    })),
  }
}
