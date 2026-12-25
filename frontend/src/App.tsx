import { AlertBadge } from './components/AlertBadge'

export default function App() {
  return (
    <div className="min-h-screen p-8">
      <header className="flex flex-wrap items-center justify-between gap-4">
        <h1 className="text-2xl font-extrabold">AirGuard 5G</h1>
        <p className="rounded-full border border-line bg-surface px-4 py-1.5 text-sm text-muted">
          Dữ liệu mô phỏng
        </p>
      </header>
      <main className="mt-8">
        <section
          aria-labelledby="legend"
          className="w-64 rounded-card border border-line bg-surface p-5 shadow-card"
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
      </main>
    </div>
  )
}
