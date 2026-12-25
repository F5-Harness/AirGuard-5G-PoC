import type { Layer } from '@deck.gl/core'
import { LineLayer, PathLayer, PolygonLayer, ScatterplotLayer, TextLayer } from '@deck.gl/layers'
import { LEVEL_INFO } from '../components/levels'
import { CLUSTER_RADIUS_PX, RING_RADII_M } from '../config'
import type { Meta, Run } from '../data/schema'
import { formatClock, type Point, type TrackState } from '../data/select'
import { clusterWatch, metersPerPixel, ringsVisible, type Cluster } from './cluster'
import { tokenRgb } from './colors'

export function buildLayers(
  run: Run,
  states: TrackState[],
  selectedId: string | null,
  onSelect: (id: string) => void,
  zoom: number | null,
  onExpand: (cluster: Cluster) => void,
  tilted: boolean,
): Layer[] {
  const { lon_deg, lat_deg } = run.meta.origin
  // Toạ độ mục tiêu là mét ENU quanh origin, không cần đổi sang kinh vĩ độ
  const meters = {
    coordinateSystem: 'meter-offsets' as const,
    coordinateOrigin: [lon_deg, lat_deg, 0] as [number, number, number],
  }
  const { singles, clusters } =
    zoom === null
      ? { singles: states, clusters: [] }
      : clusterWatch(states, CLUSTER_RADIUS_PX * metersPerPixel(zoom, lat_deg), selectedId)
  const selected = states.filter((s) => s.id === selectedId)
  const labelled = singles.filter(
    (s) => s.id === selectedId || s.current.level === 'danger' || s.lost,
  )

  const zones = new PolygonLayer<Meta['zones'][number]>({
    ...meters,
    id: 'zones',
    data: run.meta.zones,
    getPolygon: (z) => z.polygon_m,
    getFillColor: [...tokenRgb('danger'), 36],
    getLineColor: tokenRgb('danger'),
    getLineWidth: 2,
    lineWidthUnits: 'pixels',
  })

  const trails = new PathLayer<TrackState>({
    ...meters,
    id: 'trails',
    data: singles.filter((s) => s.trail.length > 1),
    getPath: (s) => s.trail,
    getColor: (s) => [...tokenRgb(s.current.level), s.id === selectedId ? 255 : 90],
    getWidth: (s) => (s.id === selectedId ? 4 : 2),
    widthUnits: 'pixels',
    // vị trí có nhiễu: khớp nối bo tròn để không thành gai nhọn, không làm mượt số liệu
    jointRounded: true,
    capRounded: true,
    updateTriggers: { getColor: selectedId, getWidth: selectedId },
  })

  // chỉ hiện khi nghiêng: bóng trên mặt đất và đường gióng lên UAV, độ cao đúng tỉ lệ
  const ground = ({ position: [x, y] }: TrackState): Point => [x, y, 0]
  const altitudeColor = (s: TrackState): [number, number, number, number] => [
    ...tokenRgb(s.current.level),
    s.lost ? 90 : 200,
  ]
  const shadows = new ScatterplotLayer<TrackState>({
    ...meters,
    id: 'shadows',
    visible: tilted,
    data: singles,
    getPosition: ground,
    getRadius: 4,
    radiusUnits: 'pixels',
    getFillColor: altitudeColor,
  })
  // LineLayer vẽ theo màn hình nên đoạn thẳng đứng vẫn có bề rộng; PathLayer thì không
  const dropLines = new LineLayer<TrackState>({
    ...meters,
    id: 'drop-lines',
    visible: tilted,
    data: singles,
    getSourcePosition: ground,
    getTargetPosition: (s) => s.position,
    getColor: altitudeColor,
    getWidth: 2,
    widthUnits: 'pixels',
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
    data: singles,
    getPosition: (s) => s.position,
    getText: (s) => LEVEL_INFO[s.current.level].symbol,
    getColor: (s) => [...tokenRgb(s.current.level), s.lost ? 110 : 255],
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
      s.lost ? `${s.id} · mất tín hiệu từ ${formatClock(s.seen_s)}` : s.id,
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

  // vòng tầm quanh gNB
  const [gx, gy] = run.meta.gnb_m
  const showRings = zoom !== null && ringsVisible(zoom, lat_deg)
  const rings = new ScatterplotLayer<number>({
    ...meters,
    id: 'rings',
    visible: showRings,
    data: RING_RADII_M,
    getPosition: () => [gx, gy, 0],
    getRadius: (r) => r,
    filled: false,
    stroked: true,
    getLineColor: [...tokenRgb('accent'), 45],
    getLineWidth: 1,
    lineWidthUnits: 'pixels',
  })
  const ringLabels = new TextLayer<{ text: string; y: number }>({
    ...meters,
    id: 'ring-labels',
    visible: showRings,
    data: [{ text: 'gNB', y: gy }, ...RING_RADII_M.map((r) => ({ text: `${r} m`, y: gy + r }))],
    getPosition: (d) => [gx, d.y, 0],
    getText: (d) => d.text,
    getColor: [...tokenRgb('muted'), 190],
    getSize: 11,
    fontFamily: 'JetBrains Mono, monospace',
  })

  const clusterDots = new ScatterplotLayer<Cluster>({
    ...meters,
    id: 'clusters',
    data: clusters,
    getPosition: (c) => c.position,
    getRadius: 20,
    radiusUnits: 'pixels',
    getFillColor: tokenRgb('watch-soft'),
    stroked: true,
    getLineColor: tokenRgb('watch'),
    getLineWidth: 2,
    lineWidthUnits: 'pixels',
    pickable: true,
    onClick: ({ object }) => object && onExpand(object),
  })
  const clusterCounts = new TextLayer<Cluster>({
    ...meters,
    id: 'cluster-counts',
    data: clusters,
    getPosition: (c) => c.position,
    getText: (c) => `+${c.ids.length}`,
    getColor: tokenRgb('ink'),
    getSize: 13,
    fontWeight: 700,
    characterSet: 'auto',
  })

  // dấu UAV vẽ sau nhãn để nhãn của mục tiêu khác không che mất mức cảnh báo
  return [
    rings,
    ringLabels,
    zones,
    shadows,
    dropLines,
    trails,
    halo,
    clusterDots,
    clusterCounts,
    labels,
    markers,
  ]
}
