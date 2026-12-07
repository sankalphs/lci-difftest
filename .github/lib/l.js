// Shared node action body. phase: pre, main or post.
const fs = require('fs'), path = require('path');
function bump() {
  const e = process.env;
  const f = path.join(e.RUNNER_TEMP, `ys_order_${e.GITHUB_JOB}_${e.GITHUB_RUN_ID}_${e.RUNNER_OS}`);
  let n = 0;
  try { n = parseInt(fs.readFileSync(f, 'utf8'), 10) || 0; } catch (_) {}
  n++;
  fs.writeFileSync(f, String(n));
  return n;
}
module.exports = function (phase) {
  const e = process.env;
  const tag = e.INPUT_TAG || 'none';
  const out = (k, v) => console.log(`DIFF::${phase}_${tag}${k}=${v}`);
  out('', 'ran');
  out('_n', bump());
  out('_state', ['STATE_who', 'STATE_p'].map((n) => (n in e ? e[n] : 'unset')).join('|'));
  if (e.GITHUB_STATE && phase !== 'post') {
    fs.appendFileSync(e.GITHUB_STATE, `who=${phase}-${tag}\n` + (phase === 'pre' ? 'p=1\n' : ''));
  }
  if (e.GITHUB_OUTPUT) fs.appendFileSync(e.GITHUB_OUTPUT, `k_${phase}=${tag}\nk=${phase}\n`);
  if ((e.INPUT_FAIL || '') === phase) { console.log(`failing ${phase} ${tag}`); process.exit(1); }
};
