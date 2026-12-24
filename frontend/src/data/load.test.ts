import { afterEach, expect, test, vi } from 'vitest'
import { makeFixture } from './fixtures'
import { loadRun } from './load'

const respond = (body: string, status = 200) =>
  vi.stubGlobal('fetch', async () => new Response(body, { status }))

afterEach(() => vi.unstubAllGlobals())

test('đọc được dữ liệu đúng schema', async () => {
  respond(JSON.stringify(makeFixture(1)))
  expect((await loadRun('data/run.json')).tracks[0].id).toBe('UAV-01')
})

test('lỗi HTTP nêu tên file và mã lỗi', async () => {
  respond('', 404)
  await expect(loadRun('data/run.json')).rejects.toThrow('data/run.json: HTTP 404')
})

test('nội dung không phải JSON thì báo rõ', async () => {
  respond('<!doctype html>')
  await expect(loadRun('data/run.json')).rejects.toThrow('không phải JSON')
})

test('sai schema thì chỉ ra trường sai', async () => {
  respond(JSON.stringify({ ...makeFixture(1), schema_version: 2 }))
  await expect(loadRun('data/run.json')).rejects.toThrow('schema_version')
})
