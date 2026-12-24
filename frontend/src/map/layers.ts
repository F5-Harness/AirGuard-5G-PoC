import type { Layer } from '@deck.gl/core'
import { GeoJsonLayer, PathLayer, ScatterplotLayer, TextLayer } from '@deck.gl/layers'
import { LEVEL_INFO } from '../components/levels'
import type { Run } from '../data/schema'
import { formatClock, type TrackState } from '../data/select'
import { tokenRgb } from './colors'

export function buildLayers(
  run: Run,
  states: TrackState[],
  selectedId: string | null,
  onSelect: (id: string) => void,
): Layer[] {
  const { lon_deg, lat_deg } = run.origin
  // Toạ độ mục tiêu là mét ENU quanh origin, không cần đổi sang kinh vĩ độ
  const meters = {
    coordinateSystem: 'meter-offsets' as const,
    coordinateOrigin: [lon_deg, lat_deg, 0] as [number, number, number],
  }
  const selected = states.filter((s) => s.id === selectedId)
  const labelled = states.filter(
    (s) => s.id === selectedId || s.current.level === 'danger' || s.current.lost,
  )

  const zone =
    run.zone &&
    new GeoJsonLayer({
      id: 'zone',
      data: run.zone as never,
      getFillColor: (f) =>
        f.properties?.kind === 'zone' ? [...tokenRgb('danger'), 36] : [0, 0, 0, 0],
      getLineColor: (f) => tokenRgb(f.properties?.kind === 'zone' ? 'danger' : 'muted'),
      getLineWidth: (f) => (f.properties?.kind === 'zone' ? 2 : 8),
      lineWidthUnits: 'pixels',
    })

  const trails = new PathLayer<TrackState>({
    ...meters,
    id: 'trails',
    data: states.filter((s) => s.trail.length > 1),
    getPath: (s) => s.trail,
    getColor: (s) => [...tokenRgb(s.current.level), s.id === selectedId ? 255 : 90],
    getWidth: (s) => (s.id === selectedId ? 4 : 2),
    widthUnits: 'pixels',
    updateTriggers: { getColor: selectedId, getWidth: selectedId },
  })

  const halo = new ScatterplotLayer<TrackState>({
    ...meters,
    id: 'selected',
    data: selected,
    getPosition: (s) => s.position,
    getRadius: 20,
    radiusUnits: 'pixels',
    filled: false,
    stroked: true,
    getLineColor: tokenRgb('accent'),
    getLineWidth: 2,
    lineWidthUnits: 'pixels',
  })

  // Ký hiệu theo mức (● ◆ ▲) để không chỉ dựa vào màu
  const markers = new TextLayer<TrackState>({
    ...meters,
    id: 'uavs',
    data: states,
    getPosition: (s) => s.position,
    getText: (s) => LEVEL_INFO[s.current.level].symbol,
    getColor: (s) => [...tokenRgb(s.current.level), s.current.lost ? 110 : 255],
    getSize: (s) => (s.id === selectedId ? 30 : 22),
    characterSet: Object.values(LEVEL_INFO).map((v) => v.symbol),
    pickable: true,
    onClick: ({ object }) => object && onSelect(object.id),
    updateTriggers: { getSize: selectedId },
  })

  const labels = new TextLayer<TrackState>({
    ...meters,
    id: 'labels',
    data: labelled,
    getPosition: (s) => s.position,
    getText: (s) =>
      s.current.lost ? `${s.id} · mất tín hiệu từ ${formatClock(s.seen_s)}` : s.id,
    getColor: tokenRgb('ink'),
    getSize: 13,
    getPixelOffset: [0, 24],
    fontFamily: 'Be Vietnam Pro, sans-serif',
    fontWeight: 700,
    characterSet: 'auto',
    background: true,
    getBackgroundColor: [...tokenRgb('surface'), 220],
    backgroundPadding: [6, 3],
  })

  return [...(zone ? [zone] : []), trails, halo, markers, labels]
}
