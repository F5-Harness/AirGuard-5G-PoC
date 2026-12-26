import { useEffect, useRef } from 'react'
import { RD_SCALE_DB } from '../../config'
import type { RdMap, SignalDetection } from '../../data/signal'
import { type Rgb, tokenRgb } from '../../map/colors'
import { level, place } from './model'

function draw(canvas: HTMLCanvasElement, map: RdMap) {
  const context = canvas.getContext('2d')
  if (!context) return
  const stops: Rgb[] = ['canvas', 'accent', 'ink'].map(tokenRgb)
  const [columns, rows] = [map.doppler_hz.length, map.range_m.length]
  const image = context.createImageData(columns, rows)
  map.power_db.forEach((line, column) =>
    line.forEach((power_db, bin) => {
      const position = level(power_db, RD_SCALE_DB) * (stops.length - 1)
      const low = Math.min(Math.floor(position), stops.length - 2)
      const mix = position - low
      const at = ((rows - 1 - bin) * columns + column) * 4
      for (let c = 0; c < 3; c++) {
        image.data[at + c] = stops[low][c] * (1 - mix) + stops[low + 1][c] * mix
      }
      image.data[at + 3] = 255
    }),
  )
  context.putImageData(image, 0, 0)
}

interface Props {
  map: RdMap
  name: string // cho trình đọc màn hình
  detections?: SignalDetection[]
  selected?: number
  onSelect?: (index: number) => void
}

export function RdPlot({ map, name, detections = [], selected, onSelect }: Props) {
  const canvas = useRef<HTMLCanvasElement>(null)
  useEffect(() => {
    if (canvas.current) draw(canvas.current, map)
  }, [map])

  const [farthest, nearest] = [map.range_m.at(-1)!, map.range_m[0]]
  const step_hz = map.doppler_hz[1] - map.doppler_hz[0]
  const edge_hz = map.doppler_hz.at(-1)! + step_hz

  return (
    <div className="grid min-h-0 flex-1 grid-cols-[auto_1fr] grid-rows-[1fr_auto] gap-x-2 gap-y-1 text-xs text-muted">
      <div className="flex flex-col justify-between text-right font-mono">
        <span>{farthest.toFixed(0)}</span>
        <span>{nearest.toFixed(0)}</span>
      </div>
      <div className="relative min-h-56">
        <canvas
          ref={canvas}
          role="img"
          aria-label={name}
          width={map.doppler_hz.length}
          height={map.range_m.length}
          className="absolute inset-0 size-full rounded-lg [image-rendering:pixelated]"
        />
        {detections.map((d, i) => {
          const spot = place(map, d.doppler_hz, d.r_bi_m)
          if (!spot) return null
          return (
            <button
              key={i}
              type="button"
              aria-label={`Chọn phát hiện ${i + 1} trên bản đồ`}
              aria-pressed={i === selected}
              onClick={() => onSelect?.(i)}
              style={{ left: `${spot.left * 100}%`, top: `${spot.top * 100}%` }}
              className="absolute size-7 -translate-1/2 cursor-pointer rounded-md border-2 border-warning aria-pressed:border-ink aria-pressed:ring-2 aria-pressed:ring-accent"
            >
              <span className="absolute top-1/2 left-full ml-1 -translate-y-1/2 rounded bg-surface px-1 font-mono font-bold text-ink">
                {i + 1}
              </span>
            </button>
          )
        })}
      </div>
      <div className="col-start-2 flex justify-between font-mono">
        <span>{map.doppler_hz[0].toFixed(0)}</span>
        <span>{((map.doppler_hz[0] + edge_hz) / 2).toFixed(0)}</span>
        <span>{edge_hz.toFixed(0)}</span>
      </div>
      <p className="col-span-2">Ngang: Doppler (Hz) · Dọc: R_bi (m)</p>
    </div>
  )
}
