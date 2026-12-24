// @vitest-environment jsdom
import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import App from './App'
import { fixtureFiles } from './data/fixtures'
import { useRunStore } from './data/store'

// jsdom không có WebGL; bản đồ được kiểm bằng ảnh chụp trình duyệt
vi.mock('./map/MapView', () => ({ MapView: () => <div>bản đồ</div> }))

const open = (search: string) => window.history.replaceState(null, '', `/${search}`)

beforeEach(() => useRunStore.setState(useRunStore.getInitialState()))
afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
  open('')
})

const serveMock = () => {
  const { meta, tracks, alerts } = fixtureFiles(30)
  const files: Record<string, unknown> = {
    'data/mock/meta.json': meta,
    'data/mock/tracks.json': tracks,
    'data/mock/alerts.json': alerts,
  }
  vi.stubGlobal('fetch', async (url: string) => Response.json(files[url]))
}

test('mặc định đọc mock và ghi rõ là mô phỏng, dữ liệu mẫu, vùng cấm tạm', async () => {
  serveMock()
  render(<App />)
  expect(await screen.findByText('bản đồ')).toBeDefined()
  expect(screen.getByText('Dữ liệu mô phỏng')).toBeDefined()
  expect(screen.getByText('Dữ liệu mẫu (mock)')).toBeDefined()
  expect(screen.getByText(/Vùng cấm tạm/)).toBeDefined()
  for (const label of ['Theo dõi', 'Cảnh báo', 'Nguy hiểm']) {
    expect(screen.getByText(label)).toBeDefined()
  }
})

test('tải file lỗi thì hiện lỗi, không lặng lẽ thay bằng fixture', async () => {
  vi.stubGlobal('fetch', async () => new Response('', { status: 404 }))
  open('?run=data/s2')
  render(<App />)
  expect((await screen.findByRole('alert')).textContent).toContain('HTTP 404')
  expect(screen.queryByText('bản đồ')).toBeNull()
  expect(screen.queryByText('Mức cảnh báo')).toBeNull()
  expect(screen.queryByText(/Dữ liệu mẫu/)).toBeNull()
})

test('tham số fixture lạ thì báo lỗi', async () => {
  open('?fixture=7')
  render(<App />)
  expect((await screen.findByRole('alert')).textContent).toContain('1 hoặc 30')
})
