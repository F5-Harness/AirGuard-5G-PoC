// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { signalFiles } from '../../data/signalFixture'
import { Signal } from './Signal'

// jsdom không có canvas; hình vẽ được kiểm bằng ảnh chụp trình duyệt
beforeEach(() => {
  vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockReturnValue(null)
  const { meta, raw, svd, detections } = signalFiles()
  const files: Record<string, unknown> = {
    'data/mock/meta.json': meta,
    'data/mock/rd_raw.json': raw,
    'data/mock/rd_svd.json': svd,
    'data/mock/detections.json': detections,
  }
  vi.stubGlobal('fetch', async (url: string) =>
    url in files ? Response.json(files[url]) : new Response('', { status: 404 }),
  )
})
afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})

const open = async () => {
  render(<Signal folder="data/mock" />)
  await screen.findByRole('heading', { name: 'Trước SVD' })
}
const metric = (name: string) => screen.getByRole('group', { name }).textContent

test('mở ra thấy hai bản đồ và số đo của phát hiện mạnh nhất', async () => {
  await open()
  expect(screen.getByRole('heading', { name: 'Sau SVD' })).toBeDefined()
  expect(metric('Quãng đường hai trạm (R_bi)')).toContain('200 m')
  expect(metric('Doppler')).toContain('100 Hz')
  expect(metric('Góc tới (θ)')).toContain('30.0°')
  expect(metric('SNR')).toContain('15.2 dB')
})

test('chọn phát hiện khác thì số đo đổi theo', async () => {
  await open()
  fireEvent.click(screen.getByRole('button', { name: 'CPI mẫu sau' }))
  expect(metric('SNR')).toContain('18.0 dB') // mạnh nhất đứng đầu
  fireEvent.click(screen.getByRole('button', { name: /^Phát hiện 2 ·/ }))
  expect(metric('SNR')).toContain('14.0 dB')
})

test('đổi UE không có phát hiện thì ghi rõ, không để số cũ', async () => {
  await open()
  fireEvent.click(screen.getByRole('button', { name: 'UE1' }))
  expect(screen.getByText('Không có phát hiện ở CPI này.')).toBeDefined()
  expect(metric('SNR')).toContain('—')
})

test('nút CPI dừng ở mẫu đầu và mẫu cuối', async () => {
  await open()
  const [prev, next] = ['CPI mẫu trước', 'CPI mẫu sau'].map((name) =>
    screen.getByRole('button', { name }),
  )
  expect(prev).toHaveProperty('disabled', true)
  fireEvent.click(next)
  expect(screen.getByText('CPI 5')).toBeDefined()
  expect(next).toHaveProperty('disabled', true)
})

test('tắt SVD thì ẩn bản đồ sau SVD và số đo, nói rõ chưa có dữ liệu', async () => {
  await open()
  const toggle = screen.getByRole('switch', { name: 'Khử nhiễu nền SVD' })
  fireEvent.click(toggle)
  expect(toggle.getAttribute('aria-checked')).toBe('false')
  expect(screen.queryByRole('img', { name: /sau SVD/ })).toBeNull()
  expect(screen.getByRole('img', { name: /trước SVD/ })).toBeDefined()
  expect(metric('SNR')).toContain('—')
  expect(screen.getByText(/chưa có phát hiện khi tắt SVD/)).toBeDefined()
  fireEvent.click(toggle)
  expect(metric('SNR')).toContain('15.2 dB')
})

test('đọc lỗi thì hiện lỗi', async () => {
  render(<Signal folder="data/khac" />)
  expect((await screen.findByRole('alert')).textContent).toContain('HTTP 404')
})

test('fixture không có bản đồ thì hướng dẫn, không bịa dữ liệu', () => {
  render(<Signal folder={null} />)
  expect(screen.getByText(/fixture không có bản đồ Range-Doppler/)).toBeDefined()
})
