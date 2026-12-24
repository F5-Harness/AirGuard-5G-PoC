import { useMemo } from 'react'
import type { Run } from '../data/schema'
import { cpiAt, trackStates } from '../data/select'
import { useRunStore } from '../data/store'

// Dữ liệu chỉ đổi khi sang CPI mới, nên không tính lại theo từng nhịp đồng hồ
export function useTrackStates(run: Run) {
  const cpi = useRunStore((s) => cpiAt(run.meta, s.t_s))
  return useMemo(() => trackStates(run, (cpi + 1) * run.meta.cpi_s), [run, cpi])
}
