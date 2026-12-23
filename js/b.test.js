import {test, expect} from 'vitest'; import {neg} from './sum.js';
test('neg', () => expect(neg(1)).toBe(-1));
test('neg0', () => expect(neg(-1)).toBe(1));   // planted
