import test from 'node:test';
import assert from 'node:assert';
import { spawnSync } from 'node:child_process';
test('the workflows pass', () => {
  const r = spawnSync('lci', ['run', '--json', ...(process.env.LCI_ARGS || '--no-cache --isolate').split(' ')], { encoding: 'utf8' });
  console.log(`lci exit ${r.status}`);
  assert.strictEqual(r.status, 0);
});
