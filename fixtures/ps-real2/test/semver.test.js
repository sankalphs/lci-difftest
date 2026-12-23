import test from 'node:test';
import assert from 'node:assert';
import { cmp } from '../src/semver.js';
test('order', () => assert.equal(cmp('1.2.0', '1.10.0'), -1));
if (process.env.STRICT) test('prerelease', () => assert.equal(cmp('1.0.0-rc', '1.0.0'), -1));
