import { expect, test } from 'bun:test';
import { sum } from '../src/main';

test('sum', () => {
  expect(sum([1, 2])).toBe(3);
});

test('planted failure', () => {
  expect(sum([2, 2])).toBe(5);
});
