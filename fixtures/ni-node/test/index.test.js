const test = require('node:test');
const assert = require('node:assert');
const m = require('../dist');
test('sum', () => assert.equal(m.sum([1, 2]), 3));
test('odds', () => assert.deepEqual(m.odds([1, 2, 3]), [1, 3]));
test('group', () => assert.deepEqual({...m.group([1, 2])}, {odd: [1], even: [2]}));
