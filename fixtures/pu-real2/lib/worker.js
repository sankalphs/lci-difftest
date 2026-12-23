async function push(r, job) { await r.cmd('LPUSH', 'jobs', JSON.stringify(job)); }
async function step(r, handler) {
  const raw = await r.cmd('RPOPLPUSH', 'jobs', 'active'); if (raw === null) return false;
  const job = JSON.parse(raw);
  try { await handler(job); await r.cmd('INCR', 'done'); }
  catch (e) { job.tries = (job.tries || 0) + 1; await r.cmd('LPUSH', job.tries > 3 ? 'dead' : 'jobs', JSON.stringify(job)); } // planted: '>' allows a 4th try
  await r.cmd('LREM', 'active', 1, raw); return true;
}
module.exports = { push, step };
