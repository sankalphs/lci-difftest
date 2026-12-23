const fs = require('fs'), path = require('path'), e = process.env;
const inp = n => e['INPUT_' + n.toUpperCase()] || '';
const stage = path.basename(process.argv[1], '.js');
const tag = inp('tag');
const order = path.join(e.RUNNER_TEMP, 'pn_order');
const E = ['E0', 'E1', 'E2', 'E3'].map(k => e[k] || '').join('|');
const f = inp('fail');
if (stage === 'main') {
  console.log(`DIFF::${tag}.main=${inp('late')} ${E} st=${e.STATE_pre || ''}`);
  fs.appendFileSync(e.GITHUB_OUTPUT, `v=nv-${tag}\n`);
  fs.appendFileSync(e.GITHUB_STATE, `m=sm-${tag}\n`);
  if (inp('env')) fs.appendFileSync(e.GITHUB_ENV, inp('env') + '\n');
  if (f === 'main') process.exitCode = 1;
  if (f === 'error') { console.log('::error::boom ' + tag); process.exitCode = 1; }
} else if (stage === 'pre') {
  console.log(`DIFF::${tag}.pre=ran`);
  fs.appendFileSync(e.GITHUB_STATE, 'pre=yes\n');
} else {
  fs.appendFileSync(order, tag + ',');
  console.log(`DIFF::${tag}.post=${inp('late')} ${E} st=${e.STATE_m || ''} order=${fs.readFileSync(order, 'utf8')}`);
  if (f === 'post') process.exitCode = 1;
}
