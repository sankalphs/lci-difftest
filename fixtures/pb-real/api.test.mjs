import test from 'node:test';
import assert from 'node:assert';
const add = async (a, b) => (await (await fetch(`http://127.0.0.1:18790/add?a=${a}&b=${b}`)).json()).sum;
test('zero', async () => assert.equal(await add(3, 0), 3));
test('adds', async () => assert.equal(await add(2, 2), 4));
