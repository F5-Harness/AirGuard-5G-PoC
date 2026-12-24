import { beforeEach, expect, test } from 'vitest'
import { makeFixture } from './fixtures'
import { useRunStore } from './store'

beforeEach(() => useRunStore.setState(useRunStore.getInitialState()))

test('nạp dữ liệu thì xem thời điểm cuối', () => {
  useRunStore.getState().setRun(makeFixture(1), true)
  expect(useRunStore.getState().t_s).toBe(60)
})

test('mục tiêu đang chọn được giữ khi dữ liệu đổi mà vẫn còn nó', () => {
  const { setRun, select } = useRunStore.getState()
  setRun(makeFixture(30), true)
  select('UAV-02')
  setRun(makeFixture(30), true)
  expect(useRunStore.getState().selectedId).toBe('UAV-02')
  setRun(makeFixture(1), true)
  expect(useRunStore.getState().selectedId).toBeNull()
})
