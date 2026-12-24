import { z } from 'zod'
import { Run } from './schema'

export async function loadRun(url: string): Promise<Run> {
  const response = await fetch(url)
  if (!response.ok) throw new Error(`Không tải được ${url}: HTTP ${response.status}`)
  let body: unknown
  try {
    body = await response.json()
  } catch (cause) {
    throw new Error(`${url} không phải JSON hợp lệ`, { cause })
  }
  const parsed = Run.safeParse(body)
  if (!parsed.success) {
    throw new Error(`${url} sai schema dữ liệu:\n${z.prettifyError(parsed.error)}`)
  }
  return parsed.data
}
