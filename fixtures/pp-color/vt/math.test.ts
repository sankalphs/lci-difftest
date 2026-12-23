import { describe, expect, test } from 'vitest'
import { add } from './math'
describe('math', () => {
  test('adds', () => { expect(add(1, 2)).toBe(3) })
  test('planted: wrong sum', () => { expect(add(2, 2)).toBe(5) })
  test('planted: object, 100% "wrong"', () => { expect({ a: 1, b: [1, 2] }).toEqual({ a: 1, b: [1, 3] }) })
  test.skip('skipped', () => {})
  test.todo('todo')
})
test('snapshot stored', () => { expect({ x: 1 }).toMatchSnapshot() })
test('snapshot new', () => { expect({ y: 2 }).toMatchSnapshot() })
test('inline new', () => { expect('v').toMatchInlineSnapshot() })
test('unicode é ✓: a,b', () => { throw new Error('boom, 50%\nline: two') })
