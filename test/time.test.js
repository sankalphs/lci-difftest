import { test } from 'node:test';
import assert from 'node:assert/strict';
import { toSeconds, toHours } from '../index.js';
test('seconds', () => assert.equal(toSeconds('1m'), 60));
test('hours', () => assert.equal(toHours('2h'), 2));
