import assert from 'node:assert';
import { test } from 'node:test';
import { add } from '../dist/index.js';
test('add', () => assert.equal(add(1, 2), 3));
