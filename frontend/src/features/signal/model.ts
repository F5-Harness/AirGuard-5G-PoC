import type { RdMap } from '../../data/signal'

export interface Peak {
  doppler_hz: number
  range_m: number
  power_db: number
}

export function peak({ doppler_hz, range_m, power_db }: RdMap): Peak {
  let best: Peak = { doppler_hz: doppler_hz[0], range_m: range_m[0], power_db: -Infinity }
  power_db.forEach((row, i) =>
    row.forEach((power, j) => {
      if (power > best.power_db) {
        best = { doppler_hz: doppler_hz[i], range_m: range_m[j], power_db: power }
      }
    }),
  )
  return best
}

// Vị trí trên thang màu, 0 đến 1
export const level = (power_db: number, [min, max]: readonly [number, number]) =>
  Math.min(Math.max((power_db - min) / (max - min), 0), 1)

// Vị trí theo tỉ lệ khung hình: Doppler tăng sang phải, quãng đường tăng lên trên.
// null khi nằm ngoài trục quãng đường.
export function place(
  map: RdMap,
  f_hz: number,
  r_m: number,
): { left: number; top: number } | null {
  const at = (axis: number[], value: number) =>
    ((value - axis[0]) / (axis[1] - axis[0]) + 0.5) / axis.length
  const up = at(map.range_m, r_m)
  if (up < 0 || up > 1) return null
  return { left: at(map.doppler_hz, f_hz), top: 1 - up }
}
