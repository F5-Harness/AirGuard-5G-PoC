import { SCHEMA_VERSION } from './schema'

// Tệp Range-Doppler nhỏ, đúng hợp đồng, chỉ dùng trong test. λ = 0,08 m cho dễ tính.
export function signalFiles() {
  const doppler_hz = [-200, -100, 0, 100]
  const map = (cpi: number, ue_id: number, static_db: number) => ({
    cpi,
    t: (cpi + 0.5) * 0.32,
    ue_id,
    range_m: [0, 100, 200],
    doppler_hz: [...doppler_hz],
    // hàng Doppler 0 có nền tĩnh, ô (100 Hz, 200 m) có mục tiêu
    power_db: doppler_hz.map((f) => [f === 0 ? static_db : 0, 0, f === 100 ? 15 : 0]),
  })
  const pairs = [
    [0, 0],
    [0, 1],
    [5, 0],
    [5, 1],
  ]
  return {
    meta: {
      schema_version: SCHEMA_VERSION,
      cpi_s: 0.32,
      carrier_hz: 299_792_458 / 0.08,
      files: { rd_raw: 'rd_raw.json', rd_svd: 'rd_svd.json', detections: 'detections.json' },
    },
    raw: pairs.map(([cpi, ue]) => map(cpi, ue, 45)),
    svd: pairs.map(([cpi, ue]) => map(cpi, ue, 0)),
    detections: [
      { cpi: 0, ue_id: 0, r_bi: 200, rdot_bi: -8, theta: Math.PI / 6, power_db: 15.2 },
      { cpi: 1, ue_id: 0, r_bi: 150, rdot_bi: -8, theta: 0, power_db: 15 },
      { cpi: 5, ue_id: 0, r_bi: 200, rdot_bi: -8, theta: 0, power_db: 14 },
      { cpi: 5, ue_id: 0, r_bi: 100, rdot_bi: 4, theta: -0.1, power_db: 18 },
    ],
  }
}
