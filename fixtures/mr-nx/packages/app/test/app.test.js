import assert from 'node:assert';
import { execFileSync } from 'node:child_process';
import { test } from 'node:test';
// planted bug: the target has no dependsOn: build
test('prints', () => assert.equal(String(execFileSync('node', ['packages/app/dist/index.js'], { cwd: process.env.NX_WORKSPACE_ROOT })), 'sum 3\n'));
