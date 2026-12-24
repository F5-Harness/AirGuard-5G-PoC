import { afterEach, expect, test, vi } from 'vitest'
import { fixtureFiles } from './fixtures'
import { loadRun } from './load'

const serve = (files: Record<string, string>) => {
  const fetched: string[] = []
  vi.stubGlobal('fetch', async (url: string) => {
    fetched.push(url)
    return new Response(files[url] ?? '', { status: url in files ? 200 : 404 })
  })
  return fetched
}

const folder = (rename: Record<string, string> = {}) => {
  const { meta, tracks, alerts } = fixtureFiles(1)
  const names = { tracks: 'tracks.json', alerts: 'alerts.json', ...rename }
  return {
    'data/mock/meta.json': JSON.stringify({ ...meta, files: names }),
    [`data/mock/${names.tracks}`]: JSON.stringify(tracks),
    [`data/mock/${names.alerts}`]: JSON.stringify(alerts),
  }
}

afterEach(() => vi.unstubAllGlobals())

test('đọc đúng các tệp ghi trong meta.files, không đoán tên', async () => {
  const fetched = serve(folder({ tracks: 't2.json' }))
  expect((await loadRun('data/mock/')).tracks[0].id).toBe('UAV-01')
  expect(fetched).toEqual(['data/mock/meta.json', 'data/mock/t2.json', 'data/mock/alerts.json'])
})

test('lỗi HTTP nêu tên tệp và mã lỗi', async () => {
  serve({})
  await expect(loadRun('data/mock')).rejects.toThrow('data/mock/meta.json: HTTP 404')
})

test('nội dung không phải JSON thì báo rõ', async () => {
  serve({ 'data/mock/meta.json': '<!doctype html>' })
  await expect(loadRun('data/mock')).rejects.toThrow('không phải JSON')
})

test('meta không liệt kê tệp cần dùng thì báo tên bảng', async () => {
  const files = folder()
  const meta = JSON.parse(files['data/mock/meta.json'])
  delete meta.files.alerts
  serve({ ...files, 'data/mock/meta.json': JSON.stringify(meta) })
  await expect(loadRun('data/mock')).rejects.toThrow(/files[\s\S]*alerts/)
})
