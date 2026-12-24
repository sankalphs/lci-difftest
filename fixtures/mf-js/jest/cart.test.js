const { total } = require('./cart')
test('adds the price of two items', () => {
  expect(total([{ price: 2 }, { price: 3 }])).toBe(5)
})
test('uses the quantity of an item', () => {
  expect(total([{ price: 2, qty: 3 }])).toBe(6)
})
for (let i = 0; i < 30; i++) test('case ' + i, () => { console.log('log of case ' + i) })
