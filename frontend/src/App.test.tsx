// @vitest-environment jsdom
import { act, cleanup, fireEvent, render, screen, within } from '@testing-library/react'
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
  expect(screen.getByRole('button', { name: 'Tín hiệu' })).toHaveProperty('disabled', true)
})

// mở fixture 30 UAV, dừng phát và xem thời điểm cuối
const openAtEnd = async () => {
  open('?fixture=30')
  render(<App />)
  await screen.findByText('bản đồ')
  act(() => {
    useRunStore.getState().togglePlay()
    useRunStore.getState().seek(60)
  })
}

const row = (id: string) => screen.getByRole('button', { name: id }).closest('tr')!

test('banner nêu số UAV nguy hiểm và tự chọn mục tiêu ưu tiên', async () => {
  await openAtEnd()
  const banner = screen.getByRole('status')
  expect(banner.textContent).toContain('3 UAV nguy hiểm')
  expect(banner.textContent).toContain('Ưu tiên: UAV-01 đã vào vùng cấm · còn 2 mục tiêu khác')
  expect(screen.getByRole('heading', { name: 'UAV-01 đang chọn' })).toBeDefined()
  expect(row('UAV-30').textContent).toContain('Mất tín hiệu')
})

test('Xác nhận đổi trạng thái, banner sang mục chưa xác nhận, Kế tiếp chọn nó', async () => {
  await openAtEnd()
  fireEvent.click(screen.getByRole('button', { name: 'Xác nhận UAV-01' }))
  expect(row('UAV-01').textContent).toContain('Đã xác nhận')
  expect(screen.getByRole('status').textContent).toContain('Ưu tiên: UAV-02')
  fireEvent.click(screen.getByRole('button', { name: 'Kế tiếp →' }))
  expect(screen.getByRole('heading', { name: 'UAV-02 đang chọn' })).toBeDefined()
})

test('lọc theo mức và chọn mục tiêu từ danh sách', async () => {
  await openAtEnd()
  fireEvent.click(screen.getByRole('button', { name: /^5\s*◆ Cảnh báo/ }))
  const table = within(screen.getByRole('table'))
  expect(table.queryByRole('button', { name: 'UAV-01' })).toBeNull()
  fireEvent.click(table.getByRole('button', { name: 'UAV-04' }))
  expect(screen.getByRole('heading', { name: 'UAV-04 đang chọn' })).toBeDefined()
})

test('diễn biến ghi lúc UAV-01 vào vùng', async () => {
  await openAtEnd()
  expect(screen.getByRole('button', { name: /00:42 UAV-01 vào vùng/ })).toBeDefined()
})

test('tải file lỗi thì hiện lỗi, không lặng lẽ thay bằng fixture', async () => {
  vi.stubGlobal('fetch', async () => new Response('', { status: 404 }))
  open('?run=data/s2')
  render(<App />)
  expect((await screen.findByRole('alert')).textContent).toContain('HTTP 404')
  expect(screen.queryByText('bản đồ')).toBeNull()
  expect(screen.queryByRole('table')).toBeNull()
  expect(screen.queryByText(/Dữ liệu mẫu/)).toBeNull()
})

test('tham số fixture lạ thì báo lỗi', async () => {
  open('?fixture=7')
  render(<App />)
  expect((await screen.findByRole('alert')).textContent).toContain('1 hoặc 30')
})

test('Báo giả không đổi mức, chỉ bỏ khỏi mục ưu tiên, và hoàn tác được', async () => {
  await openAtEnd()
  fireEvent.click(screen.getByRole('button', { name: 'Báo giả' }))
  expect(row('UAV-01').textContent).toContain('Báo giả')
  expect(row('UAV-01').textContent).toContain('Nguy hiểm')
  const banner = screen.getByRole('status')
  expect(banner.textContent).toContain('3 UAV nguy hiểm')
  expect(banner.textContent).toContain('Ưu tiên: UAV-02')
  fireEvent.click(screen.getByRole('button', { name: 'Bỏ báo giả' }))
  expect(row('UAV-01').textContent).toContain('Chưa xác nhận')
})

test('cuộn xuống mà có cảnh báo mới thì hiện nút về đầu danh sách', async () => {
  open('?fixture=1')
  render(<App />)
  await screen.findByText('bản đồ')
  act(() => {
    useRunStore.getState().togglePlay()
    useRunStore.getState().seek(10)
  })
  const list = screen.getByRole('region', { name: 'Danh sách cuộn' })
  const newAlert = () => screen.queryByRole('button', { name: /Có cảnh báo mới/ })
  list.scrollTop = 200
  expect(newAlert()).toBeNull()
  act(() => useRunStore.getState().seek(30)) // UAV-01 lên Cảnh báo ở giây 24
  fireEvent.click(newAlert()!)
  expect(list.scrollTop).toBe(0)
  expect(newAlert()).toBeNull()
})
