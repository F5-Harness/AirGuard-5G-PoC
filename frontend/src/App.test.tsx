// @vitest-environment jsdom
import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, expect, test } from 'vitest'
import App from './App'

afterEach(cleanup)

test('khung app luôn ghi rõ dữ liệu mô phỏng và chú giải đủ 3 mức', () => {
  render(<App />)
  expect(screen.getByText('Dữ liệu mô phỏng')).toBeDefined()
  for (const label of ['Theo dõi', 'Cảnh báo', 'Nguy hiểm']) {
    expect(screen.getByText(label)).toBeDefined()
  }
})
