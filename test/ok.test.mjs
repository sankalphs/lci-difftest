import test from 'node:test';
import assert from 'node:assert';
test('add', async () => assert.equal(await (await fetch(`http://127.0.0.1:${process.env.PORT}/add?a=2&b=3`)).text(), '5'));
