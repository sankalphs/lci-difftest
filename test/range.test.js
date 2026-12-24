const test = require('node:test');
const assert = require('node:assert');
const {inRange} = require('../src/range');
test('in', () => { assert(inRange(10)); assert(!inRange(11)); assert(!inRange('a')); });
