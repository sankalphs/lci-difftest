const test = require('node:test');
const assert = require('node:assert');
const { add, mul } = require('../src/math');

test('add works', () => {
  assert.strictEqual(add(2, 3), 5);
});

test('mul works (planted bug)', () => {
  assert.strictEqual(mul(2, 3), 6);
});

test('CI is set', () => {
  assert.strictEqual(process.env.CI, 'true');
});
