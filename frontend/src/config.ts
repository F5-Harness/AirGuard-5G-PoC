// Hằng số hiển thị chỉnh được. Không thuộc hợp đồng dữ liệu, không đổi mức của Python.
export const CLUSTER_RADIUS_PX = 36 // dấu Theo dõi cách nhau dưới mức này thì gom
export const RING_RADII_M = [250, 500, 750, 1000] // vòng tầm quanh gNB
export const LEVEL_DOWN_HOLD_S = 1 // Diễn biến chỉ ghi hạ mức khi đã giữ đủ lâu
export const MAP_TILT_DEG = 55 // góc nghiêng khi bật 3D (MapLibre cho tối đa 60)
export const RD_SCALE_DB = [0, 30] as const // thang màu chung của bản đồ trước và sau SVD
