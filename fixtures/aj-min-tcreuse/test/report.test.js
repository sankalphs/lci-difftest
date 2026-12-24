import test from 'node:test';
import assert from 'node:assert';
import {open} from '../db.js';
test('report', async () => {                  // planted bug: nobody makes the order
  const db = await open();
  const status = await db.get('order:1');
  await db.close();
  assert.equal(status, 'paid');
});
