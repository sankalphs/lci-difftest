import { test } from 'node:test';
import assert from 'node:assert/strict';
import { total, average } from '../index.js';
test('app total', () => assert.equal(total([1, 2, 3]), 6));
test('app average', () => assert.equal(average([2, 4]), 3));
