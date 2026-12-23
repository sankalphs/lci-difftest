const test = require('node:test');
const assert = require('node:assert');
test('ms', () => assert.equal(require('ms')('2 days'), 172800000));
test('wrong', () => assert.equal(require('ms')(1000), '1 s'));
