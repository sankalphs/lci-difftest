// Shared node action body: phase is pre, main or post.
const fs = require('fs');
module.exports = function (phase) {
  const e = process.env;
  const tag = e.INPUT_TAG || e.T || 'none';
  const out = (k, v) => console.log(`DIFF::${phase}_${tag}${k}=${v}`);
  const st = (n) => (n in e ? e[n] : 'unset');
  out('', 'ran');
  out('_state', ['STATE_who', 'STATE_p', 'STATE_rs', 'STATE_cs'].map(st).join('|'));
  if ('INPUT_VAL' in e) out('_val', e.INPUT_VAL);
  if ('POSTENV_a' in e) out('_postenv', e.POSTENV_a);
  if (e.GITHUB_STATE && phase !== 'post') {
    fs.appendFileSync(e.GITHUB_STATE, `who=${phase}-${tag}\n` + (phase === 'pre' ? 'p=1\n' : ''));
  }
  if (e.GITHUB_OUTPUT) {
    fs.appendFileSync(e.GITHUB_OUTPUT, `k=${phase}\n` + (phase === 'post' ? 'pk=post\n' : ''));
  }
  if (phase === 'post' && e.GITHUB_ENV) fs.appendFileSync(e.GITHUB_ENV, `POSTENV_${tag}=yes\n`);
  if ((e.INPUT_FAIL || '') === phase) process.exit(1);
};
