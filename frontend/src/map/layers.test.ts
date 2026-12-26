import { expect, test, vi } from 'vitest'
import { makeFixture } from '../data/fixtures'
import { trackStates } from '../data/select'
import { buildLayers } from './layers'

// token màu đọc từ CSS lúc chạy, ở đây không có trang
vi.mock('./colors', () => ({ tokenRgb: () => [0, 0, 0] }))

const run = makeFixture(1)
const states = trackStates(run, 30)
const layers = (tilted: boolean) =>
  buildLayers(run, states, null, () => {}, null, () => {}, tilted)
const find = (tilted: boolean, id: string) => layers(tilted).find((l) => l.id === id)!

test('nhìn từ trên xuống thì ẩn đường gióng, nghiêng thì hiện', () => {
  for (const id of ['drop-lines', 'shadows']) {
    expect(find(false, id).props.visible).toBe(false)
    expect(find(true, id).props.visible).toBe(true)
  }
})

test('nhãn mục tiêu mất dấu ghi thời điểm cuối còn thấy', () => {
  const [state] = states
  const [layer] = buildLayers(run, [{ ...state, lost: true, seen_s: 30 }], null, () => {}, null, () => {}, false)
    .filter((l) => l.id === 'labels')
  const { getText, data } = layer.props as unknown as {
    getText: (s: typeof state) => string
    data: (typeof state)[]
  }
  expect(getText(data[0])).toBe('UAV-01 · mất dấu từ 00:30')
})

test('đường gióng nối mặt đất với đúng độ cao của UAV', () => {
  const { props } = find(true, 'drop-lines') as unknown as {
    props: {
      getSourcePosition: (s: (typeof states)[number]) => number[]
      getTargetPosition: (s: (typeof states)[number]) => number[]
    }
  }
  const [x, y, z] = states[0].position
  expect(z).toBeGreaterThan(0)
  expect(props.getSourcePosition(states[0])).toEqual([x, y, 0])
  expect(props.getTargetPosition(states[0])).toEqual([x, y, z])
})
