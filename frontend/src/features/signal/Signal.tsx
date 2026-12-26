import { ChevronLeft, ChevronRight } from 'lucide-react'
import { type ReactNode, useEffect, useState } from 'react'
import { RD_SCALE_DB } from '../../config'
import { formatClock } from '../../data/select'
import { loadSignal, type SignalRun } from '../../data/signal'
import { BUTTON, CARD, meters } from '../format'
import { type Peak, peak } from './model'
import { RdPlot } from './RdPlot'

const PAGE = 'absolute inset-0 overflow-auto px-8 pt-24 pb-8'
const CHIP = `${BUTTON} aria-pressed:border-accent aria-pressed:bg-accent aria-pressed:text-on-accent`

// folder = null khi đang dùng ?fixture: fixture không có bản đồ Range-Doppler
export function Signal({ folder }: { folder: string | null }) {
  const [run, setRun] = useState<SignalRun | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (folder === null) return
    let stale = false
    loadSignal(folder).then(
      (loaded) => !stale && setRun(loaded),
      (cause: unknown) => !stale && setError(cause instanceof Error ? cause.message : String(cause)),
    )
    return () => {
      stale = true
    }
  }, [folder])

  if (run) return <SignalView run={run} />
  return (
    <main className={PAGE}>
      {error ? (
        <div
          role="alert"
          className="max-w-2xl rounded-card border border-danger bg-danger-soft p-5 whitespace-pre-wrap text-danger-ink"
        >
          {error}
        </div>
      ) : (
        <p className="text-muted">
          {folder === null
            ? 'Dữ liệu fixture không có bản đồ Range-Doppler. Bỏ ?fixture trên địa chỉ để đọc mock.'
            : 'Đang tải bản đồ Range-Doppler…'}
        </p>
      )}
    </main>
  )
}

const describe = ({ power_db, doppler_hz, range_m }: Peak) =>
  `${power_db.toFixed(1)} dB tại ${doppler_hz.toFixed(0)} Hz, ${meters(range_m)}`

function SignalView({ run }: { run: SignalRun }) {
  const cpis = [...new Set(run.frames.map((f) => f.cpi))]
  const ues = [...new Set(run.frames.map((f) => f.ue_id))].sort((a, b) => a - b)
  const [cpiIndex, setCpiIndex] = useState(0)
  const [ue, setUe] = useState(ues[0])
  const [svdOn, setSvdOn] = useState(true)
  const [selected, setSelected] = useState(0)

  const cpi = cpis[cpiIndex]
  const frame = run.frames.find((f) => f.cpi === cpi && f.ue_id === ue)
  // phát hiện trong dữ liệu là sau SVD; chưa có bản trước SVD (#71) nên tắt SVD thì không hiện
  const detections = svdOn && frame ? frame.detections : []
  const chosen = detections[selected]

  const goTo = (index: number) => {
    setCpiIndex(index)
    setSelected(0)
  }

  const metrics = [
    ['Quãng đường hai trạm (R_bi)', chosen && meters(chosen.r_bi_m)],
    ['Doppler', chosen && `${chosen.doppler_hz.toFixed(0)} Hz`],
    ['Góc tới (θ)', chosen && `${((chosen.theta_rad * 180) / Math.PI).toFixed(1)}°`],
    ['SNR', chosen && `${chosen.snr_db.toFixed(1)} dB`],
  ] as const

  return (
    <main className={`${PAGE} flex flex-col gap-4`}>
      <section
        aria-label="Điều khiển"
        className={`${CARD} mx-auto flex w-full max-w-5xl shrink-0 flex-wrap items-center justify-between gap-x-8 gap-y-3 px-5 py-3`}
      >
        <div>
          <h2 id="svd" className="font-bold">
            Khử nhiễu nền SVD
          </h2>
          <p className="text-sm text-muted">
            {svdOn ? 'Đang bật · áp dụng cho kết quả phát hiện' : 'Đang tắt · chỉ xem bản đồ gốc'}
          </p>
        </div>
        <div role="group" aria-label="Cặp phát-thu" className="flex items-center gap-2 text-sm">
          <span>Cặp phát-thu</span>
          {ues.map((id) => (
            <button
              key={id}
              type="button"
              aria-pressed={id === ue}
              onClick={() => {
                setUe(id)
                setSelected(0)
              }}
              className={CHIP}
            >
              UE{id}
            </button>
          ))}
        </div>
        <div className="flex items-center gap-2 text-sm">
          <button
            type="button"
            aria-label="CPI mẫu trước"
            disabled={cpiIndex === 0}
            onClick={() => goTo(cpiIndex - 1)}
            className={`${BUTTON} px-3`}
          >
            <ChevronLeft size={18} />
          </button>
          <p className="w-36 text-center font-mono">
            <span className="font-bold">CPI {cpi}</span>
            <span className="block text-xs text-muted">
              {frame && formatClock(frame.t_s)} · mẫu {cpiIndex + 1}/{cpis.length}
            </span>
          </p>
          <button
            type="button"
            aria-label="CPI mẫu sau"
            disabled={cpiIndex === cpis.length - 1}
            onClick={() => goTo(cpiIndex + 1)}
            className={`${BUTTON} px-3`}
          >
            <ChevronRight size={18} />
          </button>
        </div>
        <button
          type="button"
          role="switch"
          aria-checked={svdOn}
          aria-labelledby="svd"
          onClick={() => setSvdOn(!svdOn)}
          className={`${BUTTON} aria-checked:border-accent aria-checked:bg-accent aria-checked:text-on-accent`}
        >
          {svdOn ? 'BẬT' : 'TẮT'}
        </button>
      </section>

      {!frame ? (
        <p className="text-muted">
          Không có bản đồ của UE{ue} ở CPI {cpi}.
        </p>
      ) : (
        <>
          <div className="grid min-h-80 flex-1 gap-4 lg:grid-cols-2">
            <MapCard title="Trước SVD" note="Vệt sáng ở Doppler 0 là nền tĩnh">
              <RdPlot map={frame.raw} name="Bản đồ Range-Doppler trước SVD" />
            </MapCard>
            <MapCard
              title="Sau SVD"
              note={svdOn ? 'Nền tĩnh đã khử, khung vàng là phát hiện' : 'SVD đang tắt'}
            >
              {svdOn ? (
                <RdPlot
                  map={frame.svd}
                  name="Bản đồ Range-Doppler sau SVD"
                  detections={detections}
                  selected={selected}
                  onSelect={setSelected}
                />
              ) : (
                <p className="m-auto text-sm text-muted">Bật SVD để xem bản đồ đã khử nền.</p>
              )}
            </MapCard>
          </div>

          <Scale />

          <div className="grid shrink-0 gap-4 lg:grid-cols-2">
            <div className="grid grid-cols-2 gap-4 xl:grid-cols-4">
              {metrics.map(([name, value]) => (
                <div key={name} role="group" aria-label={name} className={`${CARD} p-4`}>
                  <p className="text-xs text-muted">{name}</p>
                  <p className="mt-2 font-mono text-2xl font-bold whitespace-nowrap">
                    {value ?? '—'}
                  </p>
                </div>
              ))}
            </div>
            <section aria-labelledby="detections" className={`${CARD} p-4 text-sm`}>
              <h2 id="detections" className="font-bold">
                Phát hiện
              </h2>
              {!svdOn && (
                <p className="py-1.5 text-muted">Dữ liệu chưa có phát hiện khi tắt SVD.</p>
              )}
              {svdOn && detections.length === 0 && (
                <p className="py-1.5 text-muted">Không có phát hiện ở CPI này.</p>
              )}
              <ul>
                {detections.map((d, i) => (
                  <li key={i} className="border-b border-line">
                    <button
                      type="button"
                      aria-pressed={i === selected}
                      onClick={() => setSelected(i)}
                      className="flex w-full cursor-pointer justify-between px-2 py-1.5 text-left aria-pressed:bg-accent/15 aria-pressed:font-bold"
                    >
                      <span>
                        Phát hiện {i + 1} · {meters(d.r_bi_m)}
                      </span>
                      <span className="font-mono">{d.snr_db.toFixed(1)} dB</span>
                    </button>
                  </li>
                ))}
              </ul>
              <p className="mt-2 text-xs text-muted">
                Đỉnh mạnh nhất trước SVD: {describe(peak(frame.raw))}
                {svdOn && <> · sau SVD: {describe(peak(frame.svd))}</>}
              </p>
            </section>
          </div>
        </>
      )}
    </main>
  )
}

function MapCard({ title, note, children }: { title: string; note: string; children: ReactNode }) {
  return (
    <section className={`${CARD} flex min-h-0 flex-col p-5`}>
      <h2 className="font-bold">{title}</h2>
      <p className="mb-2 text-sm text-muted">{note}</p>
      {children}
    </section>
  )
}

function Scale() {
  const [min, max] = RD_SCALE_DB
  return (
    <p className="flex shrink-0 items-center justify-center gap-2 text-xs text-muted">
      <span className="font-mono">≤ {min} dB</span>
      <span
        aria-hidden="true"
        className="h-2.5 w-48 rounded-full border border-line bg-linear-to-r/srgb from-canvas via-accent to-ink"
      />
      <span className="font-mono">≥ {max} dB</span>
      <span>so với nền nhiễu, chung cho hai bản đồ</span>
    </p>
  )
}
