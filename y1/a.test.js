const test = require('node:test');
const assert = require('node:assert');
test('adds', () => assert.strictEqual(1 + 1, 2));
test('planted failure', { skip: process.env.UF_PLANT !== '1' }, () => assert.strictEqual(1 + 1, 3));
