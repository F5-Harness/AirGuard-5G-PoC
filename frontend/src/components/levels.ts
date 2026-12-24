import { Circle, Diamond, Triangle } from 'lucide-react'
import type { Level } from '../data/schema'

// Mỗi mức khác nhau ở cả chữ, hình và màu (không chỉ dựa vào màu)
export const LEVEL_INFO: Record<
  Level,
  { label: string; Icon: typeof Circle; symbol: string; colors: string }
> = {
  watch: { label: 'Theo dõi', Icon: Circle, symbol: '●', colors: 'bg-watch-soft text-watch-ink' },
  warning: {
    label: 'Cảnh báo',
    Icon: Diamond,
    symbol: '◆',
    colors: 'bg-warning-soft text-warning-ink',
  },
  danger: {
    label: 'Nguy hiểm',
    Icon: Triangle,
    symbol: '▲',
    colors: 'bg-danger-soft text-danger-ink',
  },
}
