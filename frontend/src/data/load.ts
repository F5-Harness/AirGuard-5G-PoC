import { Meta, parseFile, parseRun, type Run } from './schema'

export async function fetchJson(url: string): Promise<unknown> {
  const response = await fetch(url)
  if (!response.ok) throw new Error(`Không tải được ${url}: HTTP ${response.status}`)
  try {
    return await response.json()
  } catch (cause) {
    throw new Error(`${url} không phải JSON hợp lệ (tệp có tồn tại không?)`, { cause })
  }
}

// Một lần chạy là một thư mục; chỉ đọc các tệp liệt kê trong meta.files
export async function loadRun(folder: string): Promise<Run> {
  const base = folder.replace(/\/+$/, '')
  const meta = await fetchJson(`${base}/meta.json`)
  const { files } = parseFile(Meta, meta, `${base}/meta.json`)
  const [tracks, alerts] = await Promise.all(
    [files.tracks, files.alerts].map((name) => fetchJson(`${base}/${name}`)),
  )
  return parseRun(meta, tracks, alerts)
}
