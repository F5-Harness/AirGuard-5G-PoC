import type { Level } from './schema'

// Mức cảnh báo theo hợp đồng dữ liệu (docs/data-contract.md)
export const CONTRACT_LEVELS = ['theo_doi', 'canh_bao', 'khan'] as const
export type ContractLevel = (typeof CONTRACT_LEVELS)[number]

const UI_LEVELS: Record<ContractLevel, Level> = {
  theo_doi: 'watch',
  canh_bao: 'warning',
  khan: 'danger',
}

/** Đổi mức trong hợp đồng sang mức của giao diện; giá trị lạ thì ném lỗi. */
export function toUiLevel(level: string): Level {
  if (!Object.hasOwn(UI_LEVELS, level)) {
    throw new Error(`Mức cảnh báo ngoài hợp đồng: ${JSON.stringify(level)}`)
  }
  return UI_LEVELS[level as ContractLevel]
}
