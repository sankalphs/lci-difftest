const test = require('node:test')
const assert = require('node:assert')
const { total } = require('./cart')

test('discount', () => {
  assert.strictEqual(total([100, 100], 10), 180)
})

test('plain 0', () => {
  assert.strictEqual(total([0]), 0)
})

test('plain 1', () => {
  assert.strictEqual(total([1]), 1)
})

test('plain 2', () => {
  assert.strictEqual(total([2]), 2)
})

test('plain 3', () => {
  assert.strictEqual(total([3]), 3)
})

test('plain 4', () => {
  assert.strictEqual(total([4]), 4)
})

test('plain 5', () => {
  assert.strictEqual(total([5]), 5)
})

test('plain 6', () => {
  assert.strictEqual(total([6]), 6)
})

test('plain 7', () => {
  assert.strictEqual(total([7]), 7)
})
