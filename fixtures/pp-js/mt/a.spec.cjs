const assert = require('assert')
describe('mocha', () => {
  it('ok', () => {})
  it('planted', () => assert.deepStrictEqual({ a: 1 }, { a: 2 }))
  it('pending')
  it('slow', d => setTimeout(d, 120))
})
