import { test, describe } from 'node:test'
import assert from 'node:assert/strict'
describe('suite', () => {
  test('ok', () => {})
  test('planted', () => assert.equal(1, 2))
  test('skip', { skip: 'why' }, () => {})
  test('todo', { todo: true }, () => assert.equal(1, 2))
})
test('snap', t => t.assert.snapshot({ a: 1 }))
