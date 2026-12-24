import { MapboxOverlay, type MapboxOverlayProps } from '@deck.gl/mapbox'
import { setWorkerUrl } from 'maplibre-gl'
import workerUrl from 'maplibre-gl/dist/maplibre-gl-worker.mjs?worker&url'
import 'maplibre-gl/dist/maplibre-gl.css'
import { useMemo, useRef, useState } from 'react'
import { Map as MapGL, useControl } from 'react-map-gl/maplibre'
import { LEVEL_INFO } from '../components/levels'
import type { Run } from '../data/schema'
import { trackStates, type TrackState } from '../data/select'
import { useRunStore } from '../data/store'
import { tokenHex } from './colors'
import { buildLayers } from './layers'
import { lonLatBounds } from './view'

// OpenFreeMap: không cần key; ghi nguồn do MapLibre tự hiện từ style
const BASEMAP_URL = 'https://tiles.openfreemap.org/styles/dark'

// MapLibre 6 không tự tìm được worker khi đóng gói bằng Vite
setWorkerUrl(workerUrl)

// Chừa chỗ cho các bảng nổi; co theo cửa sổ để khung nhỏ không bị âm
function panelPadding() {
  const k = Math.min(1, window.innerWidth / 1440, window.innerHeight / 900)
  return { top: 240 * k, bottom: 200 * k, left: 440 * k, right: 380 * k }
}

function DeckOverlay(props: MapboxOverlayProps) {
  const overlay = useControl(() => new MapboxOverlay(props))
  overlay.setProps(props)
  return null
}

export function MapView({ run }: { run: Run }) {
  const t_s = useRunStore((s) => s.t_s)
  const selectedId = useRunStore((s) => s.selectedId)
  const select = useRunStore((s) => s.select)
  const [offline, setOffline] = useState(false)
  const styled = useRef(false)
  const states = useMemo(() => trackStates(run, t_s), [run, t_s])
  const offlineStyle = useMemo(
    () => ({
      version: 8 as const,
      sources: {},
      layers: [
        {
          id: 'canvas',
          type: 'background' as const,
          paint: { 'background-color': tokenHex('canvas') },
        },
      ],
    }),
    [],
  )

  return (
    <>
      <MapGL
        initialViewState={{
          bounds: lonLatBounds(run),
          fitBoundsOptions: { padding: panelPadding(), maxZoom: 17 },
        }}
        mapStyle={offline ? offlineStyle : BASEMAP_URL}
        attributionControl={{ compact: false }}
        onStyleData={() => (styled.current = true)}
        onError={({ error }) => {
          console.warn(error)
          // chỉ đổi nền khi không tải được style; lỗi lẻ của vài ô bản đồ thì bỏ qua
          if (!styled.current) setOffline(true)
        }}
      >
        <DeckOverlay
          layers={buildLayers(run, states, selectedId, select)}
          getTooltip={({ object }) => {
            const state = object as Partial<TrackState> | null | undefined
            return state?.current
              ? `${state.id} · ${LEVEL_INFO[state.current.level].label}`
              : null
          }}
        />
      </MapGL>
      {offline && (
        <p
          role="status"
          className="absolute bottom-8 left-1/2 -translate-x-1/2 rounded-full border border-line bg-surface px-4 py-1.5 text-sm text-muted"
        >
          Không tải được bản đồ nền. Đang hiển thị nền trống.
        </p>
      )}
    </>
  )
}
