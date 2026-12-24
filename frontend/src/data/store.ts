import { create } from 'zustand'
import type { Run } from './schema'

interface State {
  run: Run | null
  isFixture: boolean
  error: string | null
  t_s: number // thời điểm đang xem
  selectedId: string | null
  setRun: (run: Run, isFixture: boolean) => void
  fail: (error: string) => void
  select: (id: string) => void
}

export const useRunStore = create<State>()((set) => ({
  run: null,
  isFixture: false,
  error: null,
  t_s: 0,
  selectedId: null,
  setRun: (run, isFixture) =>
    set(({ selectedId }) => ({
      run,
      isFixture,
      error: null,
      t_s: run.scenario.duration_s,
      selectedId: run.tracks.some((t) => t.id === selectedId) ? selectedId : null,
    })),
  fail: (error) => set({ run: null, error }),
  select: (selectedId) => set({ selectedId }),
}))
