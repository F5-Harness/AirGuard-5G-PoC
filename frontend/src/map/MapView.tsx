import { MapboxOverlay, type MapboxOverlayProps } from '@deck.gl/mapbox'
import { setWorkerUrl } from 'maplibre-gl'
import workerUrl from 'maplibre-gl/dist/maplibre-gl-worker.mjs?worker&url'
import 'maplibre-gl/dist/maplibre-gl.css'
import { useMemo, useRef, useState } from 'react'
import {
  AttributionControl,
  Map as MapGL,
  Marker,
  useControl,
  type MapInstance,
} from 'react-map-gl/maplibre'
import { LEVEL_INFO } from '../components/levels'
import { MAP_TILT_DEG, RING_RADII_M } from '../config'
import type { Run } from '../data/schema'
import type { TrackState } from '../data/select'
import { useRunStore } from '../data/store'
import { useTrackStates } from '../features/useTrackStates'
import { metersPerPixel, ringsVisible } from './cluster'
import { tokenHex } from './colors'
import { buildLayers } from './layers'
import { lonLatBounds, toLonLat } from './view'

// OpenFreeMap: không cần key; có nền thì MapLibre tự hiện ghi nguồn từ style
const BASEMAP_URL = 'https://tiles.openfreemap.org/styles/dark'
// Ranh giới sân bay lấy từ OpenStreetMap (ODbL), nên mất nền vẫn phải ghi nguồn
const OSM_CREDIT = '© OpenStreetMap contributors'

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
  const selectedId = useRunStore((s) => s.selectedId)
  const select = useRunStore((s) => s.select)
  const [offline, setOffline] = useState(false)
  const styled = useRef(false)
  const [map, setMap] = useState<MapInstance | null>(null)
  const [zoom, setZoom] = useState<number | null>(null)
  const [tilted, setTilted] = useState(false) // theo góc thật của bản đồ, kể cả khi kéo chuột
  const states = useTrackStates(run)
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

  const lonLat = toLonLat(run.meta.origin)
  const [gx, gy] = run.meta.gnb_m
  const [gnbLon, gnbLat] = lonLat(gx, gy)
  // đường kính vệt quét trên màn hình, khớp vòng tầm ngoài cùng
  const { lat_deg } = run.meta.origin
  const sweep_px =
    zoom !== null && ringsVisible(zoom, lat_deg) ? (2 * RING_RADII_M.at(-1)!) / metersPerPixel(zoom, lat_deg) : 0

  return (
    <>
      <MapGL
        onLoad={(e) => {
          setMap(e.target)
          setZoom(e.target.getZoom())
        }}
        onZoom={(e) => setZoom(e.viewState.zoom)}
        onPitch={(e) => setTilted(e.viewState.pitch > 0)}
        initialViewState={{
          bounds: lonLatBounds(run),
          fitBoundsOptions: { padding: panelPadding(), maxZoom: 17 },
        }}
        mapStyle={offline ? offlineStyle : BASEMAP_URL}
        attributionControl={false}
        onStyleData={() => (styled.current = true)}
        onError={({ error }) => {
          console.warn(error)
          // chỉ đổi nền khi không tải được style; lỗi lẻ của vài ô bản đồ thì bỏ qua
          if (!styled.current) setOffline(true)
        }}
      >
        {/* góc dưới trái để không nằm dưới thanh phát */}
        <AttributionControl
          key={String(offline)} // chỉ đọc prop lúc tạo
          position="bottom-left"
          compact={false}
          customAttribution={offline ? OSM_CREDIT : undefined}
        />
        <DeckOverlay
          layers={buildLayers(
            run,
            states,
            selectedId,
            select,
            zoom,
            ({ position }) =>
              map?.easeTo({
                center: lonLat(position[0], position[1]),
                zoom: (zoom ?? 12) + 1.5,
              }),
            tilted,
          )}
          getTooltip={({ object }) => {
            const state = object as Partial<TrackState> | null | undefined
            return state?.current
              ? `${state.id} · ${LEVEL_INFO[state.current.level].label}`
              : null
          }}
        />
        {/* vệt quét chỉ để trang trí; hệ thống không phải radar quay */}
        {sweep_px > 0 && (
          // nằm trên mặt đất cùng vòng tầm khi bản đồ nghiêng
          <Marker
            longitude={gnbLon}
            latitude={gnbLat}
            pitchAlignment="map"
            rotationAlignment="map"
            style={{ pointerEvents: 'none' }}
          >
            <div
              aria-hidden="true"
              className="animate-[spin_6s_linear_infinite] rounded-full motion-reduce:hidden"
              style={{
                width: sweep_px,
                height: sweep_px,
                background:
                  'conic-gradient(transparent 0 300deg, color-mix(in srgb, var(--color-accent) 14%, transparent) 360deg)',
              }}
            />
          </Marker>
        )}
        {/* vòng nhấp nháy là phần tử HTML trên mặt đất, khi nghiêng sẽ lệch khỏi UAV trên cao */}
        {states
          .filter((s) => !tilted && s.current.level === 'danger' && !s.lost)
          .map((s) => {
            const [longitude, latitude] = lonLat(s.position[0], s.position[1])
            return (
              <Marker
                key={s.id}
                longitude={longitude}
                latitude={latitude}
                style={{ pointerEvents: 'none' }}
              >
                <span
                  aria-hidden="true"
                  className="block size-11 animate-ping rounded-full border-2 border-danger motion-reduce:hidden"
                />
              </Marker>
            )
          })}
      </MapGL>
      <button
        type="button"
        aria-pressed={tilted}
        disabled={!map}
        onClick={() => map?.easeTo(tilted ? { pitch: 0, bearing: 0 } : { pitch: MAP_TILT_DEG })}
        className={`absolute top-28 right-8 z-10 min-h-11 rounded-full border border-line px-5 text-sm font-bold disabled:opacity-40 ${tilted ? 'bg-accent text-on-accent' : 'bg-surface'}`}
      >
        Góc nhìn 3D
      </button>
      {offline && (
        <p
          role="status"
          className="absolute top-16 right-8 z-10 rounded-full border border-line bg-surface px-4 py-1.5 text-sm text-muted"
        >
          Không tải được bản đồ nền. Đang hiển thị nền trống.
        </p>
      )}
    </>
  )
}
