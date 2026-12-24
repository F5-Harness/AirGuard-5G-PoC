import { create } from 'zustand'
import type { Mark, Marks } from '../features/monitor/model'
import type { Run } from './schema'

export const SPEEDS = [1, 2, 4] as const

interface State {
  run: Run | null
  isFixture: boolean
  error: string | null
  t_s: number // thời điểm đang xem trong bản ghi
  playing: boolean
  speed: (typeof SPEEDS)[number]
  selectedId: string | null
  marks: Marks // Xác nhận, Báo giả
  setRun: (run: Run, isFixture: boolean) => void
  fail: (error: string) => void
  select: (id: string) => void
  mark: (id: string, mark: Mark) => void
  unmark: (id: string) => void
  seek: (t_s: number) => void
  advance: (dt_s: number) => void
  togglePlay: () => void
  setSpeed: (speed: State['speed']) => void
}

export const useRunStore = create<State>()((set) => ({
  run: null,
  isFixture: false,
  error: null,
  t_s: 0,
  playing: false,
  speed: 1,
  selectedId: null,
  marks: {},
  setRun: (run, isFixture) =>
    set(({ selectedId }) => ({
      run,
      isFixture,
      error: null,
      t_s: 0,
      playing: true,
      marks: {},
      selectedId: run.tracks.some((t) => t.id === selectedId) ? selectedId : null,
    })),
  fail: (error) => set({ run: null, error, playing: false }),
  select: (selectedId) => set({ selectedId }),
  mark: (id, mark) => set(({ marks }) => ({ marks: { ...marks, [id]: mark } })),
  unmark: (id) =>
    set(({ marks }) => ({
      marks: Object.fromEntries(Object.entries(marks).filter(([key]) => key !== id)),
    })),
  seek: (t_s) => set({ t_s }),
  advance: (dt_s) =>
    set(({ run, t_s, speed }) => {
      if (!run) return {}
      const next = t_s + dt_s * speed
      const end = run.meta.duration_s
      return next < end ? { t_s: next } : { t_s: end, playing: false }
    }),
  togglePlay: () =>
    set(({ run, playing, t_s }) => ({
      playing: !playing,
      // bấm phát khi đã hết bản ghi thì phát lại từ đầu
      t_s: !playing && run && t_s >= run.meta.duration_s ? 0 : t_s,
    })),
  setSpeed: (speed) => set({ speed }),
}))
