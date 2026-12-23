const test = require('node:test');
const assert = require('node:assert');
const n = require('is-number');
test('a', () => assert.ok(n('5')));
test('b', () => assert.ok(n('')));
test('c', {skip: true}, () => {});
