export type Rgb = [number, number, number]

export function hexToRgb(hex: string): Rgb {
  const match = /^#([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2})$/i.exec(hex.trim())
  if (!match) throw new Error(`Màu phải có dạng #rrggbb, nhận "${hex}"`)
  return [parseInt(match[1], 16), parseInt(match[2], 16), parseInt(match[3], 16)]
}

export const tokenHex = (name: string) =>
  getComputedStyle(document.documentElement).getPropertyValue(`--color-${name}`).trim()

// deck.gl cần mảng RGB nên đọc token CSS lúc chạy, không chép mã màu
export const tokenRgb = (name: string): Rgb => hexToRgb(tokenHex(name))
