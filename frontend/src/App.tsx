import { useEffect } from 'react'
import { AlertBadge } from './components/AlertBadge'
import { loadFromQuery } from './data/source'
import { useRunStore } from './data/store'
import { MapView } from './map/MapView'

const CHIP = 'rounded-full border border-line bg-surface px-4 py-1.5 text-sm text-muted'

export default function App() {
  const { run, isFixture, error, setRun, fail } = useRunStore()

  useEffect(() => {
    loadFromQuery(window.location.search).then(
      ({ run, isFixture }) => setRun(run, isFixture),
      (cause: unknown) => fail(cause instanceof Error ? cause.message : String(cause)),
    )
  }, [setRun, fail])

  return (
    <div className="relative h-screen overflow-hidden">
      {run && (
        <main className="absolute inset-0">
          <MapView run={run} />
        </main>
      )}

      <header className="pointer-events-none absolute inset-x-0 top-0 flex flex-wrap items-center justify-between gap-4 p-8">
        <h1 className="text-2xl font-extrabold">AirGuard 5G</h1>
        <div className="flex flex-wrap gap-2">
          {isFixture && run && <p className={CHIP}>Dữ liệu mẫu (fixture)</p>}
          {run?.zone && run.zone_provisional && (
            <p className={CHIP}>Vùng cấm tạm, chưa phải ranh thật</p>
          )}
          {run && !run.zone && <p className={CHIP}>Chưa có dữ liệu vùng cấm</p>}
          <p className={CHIP}>Dữ liệu mô phỏng</p>
        </div>
      </header>

      {!run && !error && <p className="p-8 pt-24 text-muted">Đang tải dữ liệu…</p>}
      {error && (
        <div
          role="alert"
          className="mx-8 mt-24 max-w-2xl rounded-card border border-danger bg-danger-soft p-5 whitespace-pre-wrap text-danger-ink"
        >
          {error}
        </div>
      )}

      {run && (
        <section
          aria-labelledby="legend"
          className="absolute top-24 left-8 w-44 rounded-card border border-line bg-surface p-5 shadow-card"
        >
          <h2 id="legend" className="mb-3 text-base font-bold">
            Mức cảnh báo
          </h2>
          <ul className="flex flex-col items-start gap-2">
            {(['danger', 'warning', 'watch'] as const).map((level) => (
              <li key={level}>
                <AlertBadge level={level} />
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  )
}
