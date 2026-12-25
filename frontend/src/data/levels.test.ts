import { expect, test } from 'vitest'
import { toUiLevel } from './levels'

test.each([
  ['theo_doi', 'watch'],
  ['canh_bao', 'warning'],
  ['khan', 'danger'],
])('%s thành %s', (contract, ui) => {
  expect(toUiLevel(contract)).toBe(ui)
})

test.each(['nguy_hiem', 'toString', ''])('giá trị ngoài hợp đồng %j thì ném lỗi', (value) => {
  expect(() => toUiLevel(value)).toThrow('ngoài hợp đồng')
})
