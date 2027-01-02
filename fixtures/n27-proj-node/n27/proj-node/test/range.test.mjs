import test from 'node:test';
import assert from 'node:assert';
import semver from 'semver';
test('in range', () => assert.ok(semver.satisfies('1.2.3', '^1.0.0')));
test('sorts numbers (planted)', () => assert.deepStrictEqual([10, 9, 1].sort(), [1, 9, 10]));
test('async', async () => { await new Promise(r => setTimeout(r, 5)); });
