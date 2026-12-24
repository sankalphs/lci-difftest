import test from 'node:test';
import assert from 'node:assert';
import {open} from '../db.js';
test('orders', async () => {
  const db = await open();
  await db.flushAll();
  await db.set('order:1', 'paid');
  assert.equal(await db.get('order:1'), 'paid');
  await db.close();
});
