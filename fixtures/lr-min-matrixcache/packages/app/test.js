const assert = require('assert');
assert.strictEqual(new RegExp(RegExp.escape('1.5')).test('105'), false);
console.log('app ok, node', process.version);
