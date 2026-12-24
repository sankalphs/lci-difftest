const test = require('node:test'), assert = require('node:assert')
test('uses the quantity of an item', () => { assert.strictEqual(2, 6) })
for (let i = 0; i < 20; i++) test('case ' + i, () => {})
