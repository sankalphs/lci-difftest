const assert = require('assert');
assert.strictEqual(new RegExp(RegExp.escape('1.5')).test('105'), false);
assert.ok(new URL(process.env.API_URL ?? 'http://localhost:3000').host);
console.log('app ok, node', process.version);
