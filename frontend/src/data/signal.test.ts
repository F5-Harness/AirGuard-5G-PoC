import { afterEach, expect, test, vi } from 'vitest'
import { loadSignal, parseSignal, toDopplerHz } from './signal'
import { signalFiles } from './signalFixture'

afterEach(() => vi.unstubAllGlobals())

const parse = (change: (files: ReturnType<typeof signalFiles>) => void = () => {}) => {
  const files = signalFiles()
  change(files)
  return parseSignal(files.meta, files.raw, files.svd, files.detections)
}

test('ghép bản đồ trước và sau SVD theo cặp CPI, UE, xếp theo thời gian', () => {
  const { frames } = parse((f) => {
    f.svd.reverse()
    f.raw.reverse()
  })
  expect(frames.map((f) => [f.cpi, f.ue_id])).toEqual([
    [0, 0],
    [0, 1],
    [5, 0],
    [5, 1],
  ])
  expect(frames[0].raw.power_db).not.toEqual(frames[0].svd.power_db)
})

test('chỉ lấy phát hiện của đúng CPI và UE, đổi rdot_bi sang Doppler', () => {
  const [first, second] = parse().frames
  expect(first.detections).toHaveLength(1)
  // fc = c / 0,08 nên λ = 0,08 m: rdot_bi −8 m/s → +100 Hz
  expect(first.detections[0].doppler_hz).toBeCloseTo(100)
  expect(second.detections).toHaveLength(0)
})

test('Doppler vượt ±prf/2 thì gập về trục như bản đồ', () => {
  const axis_hz = [-200, -100, 0, 100]
  expect(toDopplerHz(-24, 0.08, axis_hz)).toBeCloseTo(-100) // 300 Hz
  expect(toDopplerHz(-16, 0.08, axis_hz)).toBeCloseTo(-200) // đúng biên
  expect(toDopplerHz(8, 0.08, axis_hz)).toBeCloseTo(-100)
})

test.each([
  ['thiếu bản đồ sau SVD', (f: ReturnType<typeof signalFiles>) => void f.svd.pop(), /CPI 5, UE1/],
  ['thừa bản đồ sau SVD', (f: ReturnType<typeof signalFiles>) => void f.raw.pop(), /CPI 5, UE1/],
  ['trùng cặp CPI, UE', (f: ReturnType<typeof signalFiles>) => void f.raw.push(f.raw[0]), /trùng/],
  [
    'số cột không khớp trục quãng đường',
    (f: ReturnType<typeof signalFiles>) => void f.raw[0].power_db[1].pop(),
    /kích thước/,
  ],
  [
    'số hàng không khớp trục Doppler',
    (f: ReturnType<typeof signalFiles>) => void f.svd[0].power_db.pop(),
    /kích thước/,
  ],
  [
    'trục trước và sau khác nhau',
    (f: ReturnType<typeof signalFiles>) => void (f.svd[0].range_m = [0, 100, 201]),
    /trục/,
  ],
  [
    'không có bản đồ nào',
    (f: ReturnType<typeof signalFiles>) => {
      f.raw.length = 0
      f.svd.length = 0
    },
    /rd_raw\.json/,
  ],
  [
    'giá trị null',
    (f: ReturnType<typeof signalFiles>) => void ((f.raw[0].power_db[0] as unknown[])[0] = null),
    /rd_raw\.json/,
  ],
])('%s thì báo lỗi, không vẽ', (_, change, message) => {
  expect(() => parse(change)).toThrow(message)
})

test('đọc đúng các tệp ghi trong meta.files', async () => {
  const { meta, raw, svd, detections } = signalFiles()
  const files: Record<string, unknown> = {
    'data/x/meta.json': { ...meta, files: { rd_raw: 'a.json', rd_svd: 'b.json', detections: 'c.json' } },
    'data/x/a.json': raw,
    'data/x/b.json': svd,
    'data/x/c.json': detections,
  }
  vi.stubGlobal('fetch', async (url: string) =>
    url in files ? Response.json(files[url]) : new Response('', { status: 404 }),
  )
  expect((await loadSignal('data/x/')).frames).toHaveLength(4)
})
