import { test } from 'node:test'; import assert from 'node:assert';
const get = (u) => fetch(u).then((r) => r.text());
test('trusted by name', async () => assert.match(await get('https://localhost:9443/'), /^hello/));
test('bad host name is refused', async () => { await assert.rejects(get('https://127.0.0.1:9443/'), (e) => /ERR_TLS_CERT_ALTNAME_INVALID/.test(e.cause.code)); });
