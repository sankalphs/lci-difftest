const assert = require('assert');
// planted bug
assert.deepStrictEqual([1, 2], [2, 1], 'planted: order');
