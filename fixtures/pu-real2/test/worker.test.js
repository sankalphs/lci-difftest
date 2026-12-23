const { test, before, after } = require('node:test'), assert = require('node:assert'), Redis = require('../lib/redis'), { push, step } = require('../lib/worker');
let r; before(async () => { r = new Redis(process.env.REDIS_URL); await r.connect(); console.log('DIFF::fresh=' + await r.cmd('DBSIZE')); }); after(() => r.close());
test('runs a job', async () => { await push(r, { id: 1 }); assert.equal(await step(r, async () => {}), true); assert.equal(await r.cmd('GET', 'done'), '1'); });
test('dead after 3 tries', async () => { let n = 0; await push(r, { id: 2 }); while (await step(r, async () => { n++; throw new Error('x'); })); assert.equal(n, 3); });
test('nothing active', async () => { assert.equal(await r.cmd('LLEN', 'active'), 0); });
