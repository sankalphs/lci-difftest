import { expect, test } from 'vitest'
const total = items => items.reduce((s, i) => s + i.price, 0)
test('uses the quantity of an item', () => {
  expect(total([{ price: 2, qty: 3 }])).toBe(6)
})
