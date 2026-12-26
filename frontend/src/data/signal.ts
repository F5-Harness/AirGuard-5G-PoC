import { z } from 'zod'
import { fetchJson } from './load'
import { parseFile, SCHEMA_VERSION } from './schema'

// Bản đồ Range-Doppler và phát hiện cho màn Tín hiệu: docs/data-contract.md, mục rd_raw.json.
// Đọc riêng khi mở màn này vì hai tệp nặng, màn Giám sát không cần.
const C_MPS = 299_792_458

const count = z.number().int().min(0)
const file = z.string().min(1)

const SignalMeta = z.object({
  schema_version: z.literal(SCHEMA_VERSION),
  cpi_s: z.number().positive(),
  carrier_hz: z.number().positive(),
  files: z.object({ rd_raw: file, rd_svd: file, detections: file }),
})

const RdMaps = z
  .array(
    z.object({
      cpi: count,
      ue_id: count,
      range_m: z.array(z.number()).min(2),
      doppler_hz: z.array(z.number()).min(2),
      power_db: z.array(z.array(z.number())), // [Doppler][quãng đường], nền nhiễu ≈ 0 dB
    }),
  )
  .min(1)
export type RdMap = z.infer<typeof RdMaps>[number]

const DetectionRows = z.array(
  z.object({
    cpi: count,
    ue_id: count,
    r_bi: z.number(),
    rdot_bi: z.number(),
    theta: z.number(),
    power_db: z.number(),
  }),
)

export interface SignalDetection {
  r_bi_m: number
  doppler_hz: number
  theta_rad: number
  snr_db: number
}

export interface SignalFrame {
  cpi: number
  t_s: number // cuối CPI, cùng mốc với màn Giám sát
  ue_id: number
  raw: RdMap
  svd: RdMap
  detections: SignalDetection[] // mạnh nhất đứng đầu
}

export interface SignalRun {
  frames: SignalFrame[]
}

// f_D = −rdot_bi / λ, gập về [−prf/2, prf/2) như trục của bản đồ
export function toDopplerHz(rdot_mps: number, wavelength_m: number, axis_hz: number[]): number {
  const start = axis_hz[0]
  const prf_hz = (axis_hz[1] - start) * axis_hz.length
  const offset = (-rdot_mps / wavelength_m - start) % prf_hz
  return start + (offset < 0 ? offset + prf_hz : offset)
}

const label = (m: { cpi: number; ue_id: number }) => `CPI ${m.cpi}, UE${m.ue_id}`

function parseMaps(body: unknown, name: string): Map<string, RdMap> {
  const maps = new Map<string, RdMap>()
  for (const map of parseFile(RdMaps, body, name)) {
    if (maps.has(label(map))) throw new Error(`${name}: trùng bản đồ ${label(map)}`)
    const { doppler_hz, range_m, power_db } = map
    if (
      power_db.length !== doppler_hz.length ||
      power_db.some((row) => row.length !== range_m.length)
    ) {
      throw new Error(
        `${name}: kích thước power_db của ${label(map)} không khớp ${doppler_hz.length} × ${range_m.length}`,
      )
    }
    maps.set(label(map), map)
  }
  return maps
}

const sameAxis = (a: number[], b: number[]) => a.length === b.length && a.every((v, i) => v === b[i])

export function parseSignal(
  meta: unknown,
  raw: unknown,
  svd: unknown,
  detections: unknown,
): SignalRun {
  const { cpi_s, carrier_hz } = parseFile(SignalMeta, meta, 'meta.json')
  const before = parseMaps(raw, 'rd_raw.json')
  const after = parseMaps(svd, 'rd_svd.json')
  const rows = parseFile(DetectionRows, detections, 'detections.json')

  for (const key of new Set([...before.keys(), ...after.keys()])) {
    if (!before.has(key)) throw new Error(`rd_raw.json thiếu bản đồ ${key}`)
    if (!after.has(key)) throw new Error(`rd_svd.json thiếu bản đồ ${key}`)
  }

  const frames = [...before].map(([key, rawMap]): SignalFrame => {
    const svdMap = after.get(key)!
    if (
      !sameAxis(rawMap.range_m, svdMap.range_m) ||
      !sameAxis(rawMap.doppler_hz, svdMap.doppler_hz)
    ) {
      throw new Error(`${key}: trục của rd_raw.json và rd_svd.json khác nhau`)
    }
    const { cpi, ue_id } = rawMap
    return {
      cpi,
      ue_id,
      t_s: (cpi + 1) * cpi_s,
      raw: rawMap,
      svd: svdMap,
      detections: rows
        .filter((d) => d.cpi === cpi && d.ue_id === ue_id)
        .map((d) => ({
          r_bi_m: d.r_bi,
          doppler_hz: toDopplerHz(d.rdot_bi, C_MPS / carrier_hz, svdMap.doppler_hz),
          theta_rad: d.theta,
          snr_db: d.power_db,
        }))
        .sort((a, b) => b.snr_db - a.snr_db),
    }
  })
  return { frames: frames.sort((a, b) => a.cpi - b.cpi || a.ue_id - b.ue_id) }
}

export async function loadSignal(folder: string): Promise<SignalRun> {
  const base = folder.replace(/\/+$/, '')
  const meta = await fetchJson(`${base}/meta.json`)
  const { files } = parseFile(SignalMeta, meta, `${base}/meta.json`)
  const [raw, svd, detections] = await Promise.all(
    [files.rd_raw, files.rd_svd, files.detections].map((name) => fetchJson(`${base}/${name}`)),
  )
  return parseSignal(meta, raw, svd, detections)
}
