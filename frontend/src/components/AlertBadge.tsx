import { Circle, Diamond, Triangle } from 'lucide-react'

// Mỗi mức khác nhau ở cả chữ, hình và màu (không chỉ dựa vào màu)
const LEVELS = {
  watch: { label: 'Theo dõi', Icon: Circle, colors: 'bg-watch-soft text-watch-ink' },
  warning: { label: 'Cảnh báo', Icon: Diamond, colors: 'bg-warning-soft text-warning-ink' },
  danger: { label: 'Nguy hiểm', Icon: Triangle, colors: 'bg-danger-soft text-danger-ink' },
}

export type Level = keyof typeof LEVELS

export function AlertBadge({ level }: { level: Level }) {
  const { label, Icon, colors } = LEVELS[level]
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-bold ${colors}`}
    >
      <Icon aria-hidden="true" size={12} fill="currentColor" />
      {label}
    </span>
  )
}
