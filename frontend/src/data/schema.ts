import { z } from 'zod'

// Hợp đồng dữ liệu v1 giữa Python và giao diện. Đơn vị SI; toạ độ ENU (m) gốc tại `origin`.
export const LEVELS = ['watch', 'warning', 'danger'] as const

const Sample = z.object({
  t_s: z.number(),
  x_m: z.number(), // đông
  y_m: z.number(), // bắc
  z_m: z.number(), // cao
  vx_mps: z.number(),
  vy_mps: z.number(),
  vz_mps: z.number(),
  level: z.enum(LEVELS),
  distance_to_zone_m: z.number().nullable(),
  lost: z.boolean(),
})

const Track = z.object({
  id: z.string().min(1),
  samples: z
    .array(Sample)
    .min(1)
    .refine((s) => s.every((v, i) => i === 0 || v.t_s > s[i - 1].t_s), 't_s phải tăng dần'),
})

// GeoJSON WGS84, thứ tự [lon, lat]
const Position = z.tuple([z.number().min(-180).max(180), z.number().min(-90).max(90)])

const ZoneFeature = z.object({
  type: z.literal('Feature'),
  properties: z.object({ kind: z.enum(['zone', 'runway']) }),
  geometry: z.discriminatedUnion('type', [
    z.object({ type: z.literal('Polygon'), coordinates: z.array(z.array(Position).min(4)).min(1) }),
    z.object({ type: z.literal('LineString'), coordinates: z.array(Position).min(2) }),
  ]),
})

export const Run = z.object({
  schema_version: z.literal(1),
  simulated: z.literal(true), // PoC chỉ hiển thị dữ liệu mô phỏng
  scenario: z.object({
    id: z.string(),
    description: z.string(),
    duration_s: z.number().positive(),
  }),
  origin: z.object({
    lat_deg: z.number().min(-90).max(90),
    lon_deg: z.number().min(-180).max(180),
  }),
  zone: z
    .object({ type: z.literal('FeatureCollection'), features: z.array(ZoneFeature).min(1) })
    .nullable(),
  zone_provisional: z.boolean(), // true: vùng cấm tạm, chưa phải ranh thật
  tracks: z
    .array(Track)
    .refine((t) => new Set(t.map((v) => v.id)).size === t.length, 'mã mục tiêu bị trùng'),
})

export type Run = z.infer<typeof Run>
export type Sample = z.infer<typeof Sample>
export type Level = (typeof LEVELS)[number]
