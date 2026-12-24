import { makeFixture } from './fixtures'
import { loadRun } from './load'
import type { Run } from './schema'

// ?run=<url> đọc file thật; không có thì dùng fixture (?fixture=1 hoặc 30).
// Đọc file lỗi thì ném lỗi, không quay về fixture.
export async function loadFromQuery(search: string): Promise<{ run: Run; isFixture: boolean }> {
  const query = new URLSearchParams(search)
  const url = query.get('run')
  if (url !== null) return { run: await loadRun(url), isFixture: false }
  const count = query.get('fixture') ?? '30'
  if (count !== '1' && count !== '30') {
    throw new Error(`Tham số fixture phải là 1 hoặc 30, nhận "${count}"`)
  }
  return { run: makeFixture(count === '1' ? 1 : 30), isFixture: true }
}
