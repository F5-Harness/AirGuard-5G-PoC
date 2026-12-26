import { makeFixture } from './fixtures'
import { loadRun } from './load'
import type { Run } from './schema'

// Đường dẫn tương đối để bản build chạy được cả khi đặt dưới thư mục con (GitHub Pages)
const MOCK_FOLDER = 'data/mock'
const MOCK_COMMAND = 'uv run python -m airguard.io.mock --out frontend/public/data/mock'

// Thư mục của lần chạy đang mở; null khi dùng ?fixture
export function runFolder(search: string): string | null {
  const query = new URLSearchParams(search)
  return query.has('fixture') ? null : (query.get('run') ?? MOCK_FOLDER)
}

// Mặc định đọc mock run; ?run=<thư mục> đọc lần chạy khác; ?fixture=1|30 dùng dữ liệu giả.
// Đọc lỗi thì ném lỗi, không tự quay về fixture.
export async function loadFromQuery(search: string): Promise<{ run: Run; isFixture: boolean }> {
  const query = new URLSearchParams(search)
  const fixture = query.get('fixture')
  if (fixture !== null) {
    if (fixture !== '1' && fixture !== '30') {
      throw new Error(`Tham số fixture phải là 1 hoặc 30, nhận "${fixture}"`)
    }
    return { run: makeFixture(fixture === '1' ? 1 : 30), isFixture: true }
  }

  const folder = query.get('run')
  if (folder !== null) return { run: await loadRun(folder), isFixture: false }
  try {
    return { run: await loadRun(MOCK_FOLDER), isFixture: false }
  } catch (cause) {
    const reason = cause instanceof Error ? cause.message : String(cause)
    throw new Error(`${reason}\n\nSinh mock run (cần PR #56, #61):\n${MOCK_COMMAND}`, { cause })
  }
}
