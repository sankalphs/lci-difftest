import test from 'node:test';
import assert from 'node:assert';
const get = async p => (await fetch(`http://127.0.0.1:${process.env.PORT}${p}`)).text();
test('add', async () => assert.equal(await get('/add?a=2&b=3'), '5'));
test('sub', async () => assert.equal(await get('/sub?a=5&b=3'), '2'));
