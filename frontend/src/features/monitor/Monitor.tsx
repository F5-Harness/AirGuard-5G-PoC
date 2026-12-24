import { useEffect } from 'react'
import type { Run } from '../../data/schema'
import { useRunStore } from '../../data/store'
import { TimeBar } from '../playback/TimeBar'
import { TargetList } from '../targets/TargetList'
import { useTrackStates } from '../useTrackStates'
import { Actions } from './Actions'
import { Banner } from './Banner'
import { Detail } from './Detail'
import { Events } from './Events'
import { nextTarget } from './model'

export function Monitor({ run }: { run: Run }) {
  const states = useTrackStates(run)
  const selectedId = useRunStore((s) => s.selectedId)
  const select = useRunStore((s) => s.select)
  const marks = useRunStore((s) => s.marks)
  const target = states.find((s) => s.id === selectedId)
  const urgent = nextTarget(
    states.filter((s) => !s.lost),
    marks,
    null,
  )?.id

  // chỉ tự chọn khi chưa chọn gì; không giành mục tiêu người dùng đang xem
  useEffect(() => {
    if (!selectedId && urgent) select(urgent)
  }, [selectedId, urgent, select])

  return (
    <>
      <div className="pointer-events-none absolute top-24 bottom-8 left-8 flex w-96 flex-col gap-4">
        <TargetList states={states} />
        <Events states={states} />
      </div>
      <div className="pointer-events-none absolute top-24 right-[26rem] bottom-8 left-[27.5rem] flex flex-col justify-between gap-4">
        <Banner states={states} />
        {target && <Actions target={target} states={states} />}
      </div>
      <div className="pointer-events-none absolute top-24 right-8 bottom-8 flex w-88 flex-col justify-between gap-4">
        <div className="mt-[clamp(0px,16vh,9rem)] flex min-h-0 flex-col">
          <Detail target={target} cpi_s={run.meta.cpi_s} />
        </div>
        <TimeBar duration_s={run.meta.duration_s} step_s={run.meta.cpi_s} />
      </div>
    </>
  )
}
