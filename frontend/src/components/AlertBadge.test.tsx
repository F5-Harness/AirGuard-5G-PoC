// @vitest-environment jsdom
import { cleanup, render } from '@testing-library/react'
import { afterEach, expect, test } from 'vitest'
import { AlertBadge } from './AlertBadge'

afterEach(cleanup)

test.each([
  ['watch', 'Theo dõi', 'lucide-circle'],
  ['warning', 'Cảnh báo', 'lucide-diamond'],
  ['danger', 'Nguy hiểm', 'lucide-triangle'],
] as const)('mức %s hiện đủ chữ, icon và màu riêng', (level, label, iconClass) => {
  const { container } = render(<AlertBadge level={level} />)
  const badge = container.firstElementChild!
  expect(badge.textContent).toBe(label)
  expect(badge.querySelector(`svg.${iconClass}[aria-hidden="true"]`)).not.toBeNull()
  expect([...badge.classList]).toEqual(
    expect.arrayContaining([`bg-${level}-soft`, `text-${level}-ink`]),
  )
})
