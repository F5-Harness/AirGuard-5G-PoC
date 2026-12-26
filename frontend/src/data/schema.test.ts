import { expect, test } from 'vitest'
import { fixtureFiles } from './fixtures'
import { parseRun } from './schema'

const parse = (breakIt: (files: any) => void = () => {}) => {
  const files: any = structuredClone(fixtureFiles(1))
  breakIt(files)
  return parseRun(files.meta, files.tracks, files.alerts)
}

test.each([1, 30] as const)('fixture %i UAV đúng hợp đồng v2', (count) => {
  const files = fixtureFiles(count)
  expect(parseRun(files.meta, files.tracks, files.alerts).tracks).toHaveLength(count)
})

test('ghép track với alert theo (cpi, track_id), không phụ thuộc thứ tự dòng', () => {
  expect(parse((f) => f.alerts.reverse())).toEqual(parse())
})

test('mức của Python được đổi sang tên hiển thị', () => {
  const run = parse((f) => {
    ;['theo_doi', 'canh_bao', 'khan'].forEach((level, i) => {
      f.alerts[i].level = level
      f.alerts[i].distance_m = 10
    })
  })
  expect(run.tracks[0].samples.slice(0, 3).map((s) => s.level)).toEqual([
    'watch',
    'warning',
    'danger',
  ])
})

test('khan được phép đi kèm distance_m > 0 (geofence giữ mức)', () => {
  const run = parse((f) => Object.assign(f.alerts[0], { level: 'khan', distance_m: 4.3 }))
  expect(run.tracks[0].samples[0]).toMatchObject({ level: 'danger', distance_m: 4.3 })
})

// đề cương 7.5: trong vùng cấm bay nhưng ngoài hành lang là canh_bao
test('canh_bao được phép đi kèm distance_m = 0', () => {
  const run = parse((f) => Object.assign(f.alerts[0], { level: 'canh_bao', distance_m: 0 }))
  expect(run.tracks[0].samples[0]).toMatchObject({ level: 'warning', distance_m: 0 })
})

test.each([
  ['schema_version 1', (f: any) => (f.meta.schema_version = 1), /schema_version/],
  ['thiếu cột', (f: any) => delete f.tracks[0].x, /tracks\.json[\s\S]*x/],
  ['sai kiểu', (f: any) => (f.tracks[0].x = '1'), /tracks\.json/],
  ['mức cảnh báo lạ', (f: any) => (f.alerts[0].level = 'danger'), /alerts\.json/],
  ['khoảng cách âm', (f: any) => (f.alerts[0].distance_m = -1), /distance_m/],
  ['zone_id lạ', (f: any) => (f.alerts[0].zone_id = 'X'), /zone_id "X"/],
  ['track thiếu alert', (f: any) => f.alerts.shift(), /track 0, CPI 0/],
  ['alert thừa', (f: any) => f.tracks.shift(), /track 0, CPI 0/],
  ['trùng dòng track', (f: any) => f.tracks.push(f.tracks[0]), /track 0, CPI 0/],
  ['không có vùng cấm', (f: any) => (f.meta.zones = []), /zones/],
])('từ chối dữ liệu %s', (_, breakIt, message) => {
  expect(() => parse(breakIt)).toThrow(message)
})
