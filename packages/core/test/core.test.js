import { test } from 'node:test';
import assert from 'node:assert/strict';
import { add, seconds } from '../index.js';
test('core add', () => assert.equal(add(2, 3), 5));
test('core seconds', () => assert.equal(seconds('2m'), 120));
