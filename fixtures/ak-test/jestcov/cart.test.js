const { total } = require('./cart')

test('adds', () => {
  expect(total([1, 2])).toBe(3)
})

test('discount', () => {
  expect(total([100, 100], 10)).toBe(180)
})
