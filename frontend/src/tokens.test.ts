/// <reference types="node" />
import { readFileSync } from 'node:fs'
import { expect, test } from 'vitest'

// Đọc thẳng file: Vitest trả chuỗi rỗng khi import CSS
const css = readFileSync(new URL('./index.css', import.meta.url), 'utf8')

const tokens = Object.fromEntries(
  [...css.matchAll(/--color-([\w-]+):\s*(#[0-9a-f]{6});/gi)].map((m) => [m[1], m[2]]),
)

// Độ sáng tương đối và tỉ lệ tương phản theo WCAG 2.x
function luminance(hex: string): number {
  const [r, g, b] = [1, 3, 5].map((i) => {
    const c = parseInt(hex.slice(i, i + 2), 16) / 255
    return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4
  })
  return 0.2126 * r + 0.7152 * g + 0.0722 * b
}

function contrast(a: string, b: string): number {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x)
  return (hi + 0.05) / (lo + 0.05)
}

// [chữ, nền] của mọi cặp màu dùng cho chữ
test.each([
  ['ink', 'canvas'],
  ['ink', 'surface'],
  ['muted', 'canvas'],
  ['muted', 'surface'],
  ['on-accent', 'accent'],
  ['danger-ink', 'danger-soft'],
  ['warning-ink', 'warning-soft'],
  ['watch-ink', 'watch-soft'],
  ['danger-ink', 'surface'],
  ['warning-ink', 'surface'],
  ['watch-ink', 'surface'],
  ['on-level', 'danger'],
  ['on-level', 'warning'],
  ['on-level', 'watch'],
])('%s trên nền %s đạt tương phản ≥ 4.5:1', (fg, bg) => {
  expect(tokens[fg], `thiếu token --color-${fg}`).toBeDefined()
  expect(tokens[bg], `thiếu token --color-${bg}`).toBeDefined()
  expect(contrast(tokens[fg], tokens[bg])).toBeGreaterThanOrEqual(4.5)
})
