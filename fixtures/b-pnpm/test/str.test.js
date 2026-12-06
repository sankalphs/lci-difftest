const test = require('node:test');
const assert = require('node:assert');

test('upper', () => {
  assert.strictEqual('a'.toUpperCase(), 'A');
});

test('planted failure', () => {
  assert.strictEqual('abc'.length, 4);
});
