const {test} = require('node:test'); const a = require('node:assert');
test('sum', () => a.strictEqual([1, 2, 3].reduce((x, y) => x + y), 6));
test('sort', () => a.deepStrictEqual([10, 9, 1].sort(), [1, 9, 10])); // planted bug: text sort
