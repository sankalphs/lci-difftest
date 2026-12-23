import test from 'node:test';
import assert from 'node:assert/strict';
import { fib } from './main.ts';
test('fib', () => assert.equal(fib(10), 55n));
