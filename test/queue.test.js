const test = require('node:test');
const assert = require('node:assert');
const { deferred, sortedCopy } = require('../lib/queue.js');

test('sortedCopy', () => {
  const xs = [3, 1, 2];
  assert.deepStrictEqual(sortedCopy(xs), [1, 2, 3]);
  assert.deepStrictEqual(xs, [3, 1, 2]);
});

test('deferred', async () => {
  const d = deferred();
  d.resolve(7);
  assert.strictEqual(await d.promise, 7);
});
