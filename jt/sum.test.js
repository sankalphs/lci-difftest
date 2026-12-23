const add = (a, b) => a + b
describe('sum', () => {
  test('adds', () => { expect(add(1, 2)).toBe(3) })
  test('planted: wrong', () => { expect(add(2, 2)).toBe(5) })
  test('snapshot stored', () => { expect({ x: 1 }).toMatchSnapshot() })
  test('snapshot new', () => { expect({ y: 1 }).toMatchSnapshot() })
  test.todo('todo')
})
test('throws', () => { throw new Error('boom, 50%') })
