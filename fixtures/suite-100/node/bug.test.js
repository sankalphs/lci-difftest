const test = require('node:test'), assert = require('node:assert'), { max } = require('./sum');
test('max', () => assert.equal(max(9, 10), 10));
