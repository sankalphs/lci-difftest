import test from 'node:test'; import assert from 'node:assert'; import {sum} from './sum.js';
test('sum', () => assert.equal(sum(1, 1), 2));
