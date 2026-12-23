import test from 'node:test';
import assert from 'node:assert';
test('setup is loaded', () => assert.equal(globalThis.answer, 42));
