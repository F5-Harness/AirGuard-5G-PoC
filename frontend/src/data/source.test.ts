import { afterEach, expect, test, vi } from 'vitest'
import { loadFromQuery, runFolder } from './source'

afterEach(() => vi.unstubAllGlobals())

const missing = () => {
  const fetched: string[] = []
  vi.stubGlobal('fetch', async (url: string) => {
    fetched.push(url)
    return new Response('', { status: 404 })
  })
  return fetched
}

test('mặc định đọc mock, thiếu thì báo lệnh sinh chứ không thay bằng fixture', async () => {
  const fetched = missing()
  await expect(loadFromQuery('')).rejects.toThrow(
    'uv run python -m airguard.io.mock --out frontend/public/data/mock',
  )
  expect(fetched).toEqual(['data/mock/meta.json'])
})

test('?run= đọc thư mục khác và không gợi ý lệnh sinh mock', async () => {
  const fetched = missing()
  await expect(loadFromQuery('?run=data/s2')).rejects.toThrow(/^(?![\s\S]*airguard\.io\.mock)/)
  expect(fetched).toEqual(['data/s2/meta.json'])
})

test('màn Tín hiệu đọc cùng thư mục với màn Giám sát; fixture thì không có', () => {
  expect(runFolder('')).toBe('data/mock')
  expect(runFolder('?run=data/s2')).toBe('data/s2')
  expect(runFolder('?fixture=30')).toBeNull()
})

test('?fixture= phải hỏi rõ', async () => {
  expect((await loadFromQuery('?fixture=1')).isFixture).toBe(true)
  await expect(loadFromQuery('?fixture=7')).rejects.toThrow('1 hoặc 30')
})
