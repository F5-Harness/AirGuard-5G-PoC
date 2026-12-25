import type { Level } from '../data/schema'
import { LEVEL_INFO } from './levels'

export function AlertBadge({ level }: { level: Level }) {
  const { label, Icon, colors } = LEVEL_INFO[level]
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-bold ${colors}`}
    >
      <Icon aria-hidden="true" size={12} fill="currentColor" />
      {label}
    </span>
  )
}
