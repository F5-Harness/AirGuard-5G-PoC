import { RING_RADII_M } from '../config'
import type { Point, TrackState } from '../data/select'

// Số mét ứng với một pixel ở mức zoom của MapLibre (ô 512 px)
export const metersPerPixel = (zoom: number, lat_deg: number) =>
  (78_271.517 * Math.cos((lat_deg * Math.PI) / 180)) / 2 ** zoom

// Vòng tầm và vệt quét chỉ vẽ khi vòng trong cùng đủ rộng, không thì nhãn dồn đè lên mục tiêu
export const ringsVisible = (zoom: number, lat_deg: number) =>
  RING_RADII_M[0] / metersPerPixel(zoom, lat_deg) >= 30

export interface Cluster {
  ids: string[]
  position: Point
}

// Chỉ gom mục Theo dõi còn tín hiệu; cảnh báo, khẩn, mất tín hiệu và mục đang chọn luôn hiện
export function clusterWatch(states: TrackState[], radius_m: number, selectedId: string | null) {
  const singles: TrackState[] = []
  const groups: TrackState[][] = []
  for (const s of states) {
    if (s.current.level !== 'watch' || s.lost || s.id === selectedId) {
      singles.push(s)
      continue
    }
    const near = groups.find(([first]) => {
      const [x, y] = first.position
      return Math.hypot(s.position[0] - x, s.position[1] - y) <= radius_m
    })
    if (near) near.push(s)
    else groups.push([s])
  }

  const mean = (group: TrackState[], axis: 0 | 1) =>
    group.reduce((sum, s) => sum + s.position[axis], 0) / group.length
  const clusters: Cluster[] = []
  for (const group of groups) {
    if (group.length === 1) singles.push(group[0])
    else clusters.push({ ids: group.map((s) => s.id), position: [mean(group, 0), mean(group, 1), 0] })
  }
  return { singles, clusters }
}
