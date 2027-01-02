const test = require('node:test'), assert = require('node:assert'), { sum } = require('./sum');
test('sum', () => assert.equal(sum(1, 2, 3), 6));
test('empty', () => assert.equal(sum(), 0));
