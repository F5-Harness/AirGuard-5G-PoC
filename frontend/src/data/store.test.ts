import { beforeEach, expect, test } from 'vitest'
import { makeFixture } from './fixtures'
import { useRunStore } from './store'

const state = () => useRunStore.getState()

beforeEach(() => useRunStore.setState(useRunStore.getInitialState()))

test('nạp dữ liệu thì phát lại từ đầu', () => {
  state().setRun(makeFixture(1), true)
  expect(state()).toMatchObject({ t_s: 0, playing: true, speed: 1 })
})

test('phát theo tốc độ và dừng ở cuối', () => {
  state().setRun(makeFixture(1), true)
  state().setSpeed(4)
  state().advance(2)
  expect(state().t_s).toBe(8)
  state().advance(100)
  expect(state()).toMatchObject({ t_s: 60, playing: false })
})

test('bấm phát khi đã hết thì phát lại từ đầu', () => {
  state().setRun(makeFixture(1), true)
  state().seek(60)
  state().togglePlay()
  state().togglePlay()
  expect(state()).toMatchObject({ t_s: 0, playing: true })
})

test('mục tiêu đang chọn được giữ khi dữ liệu đổi mà vẫn còn nó', () => {
  state().setRun(makeFixture(30), true)
  state().select('UAV-02')
  state().setRun(makeFixture(30), true)
  expect(state().selectedId).toBe('UAV-02')
  state().setRun(makeFixture(1), true)
  expect(state().selectedId).toBeNull()
})
