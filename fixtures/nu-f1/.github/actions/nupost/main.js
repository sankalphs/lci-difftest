const fs = require('fs'), path = require('path'), e = process.env;
const inp = n => e['INPUT_' + n.toUpperCase()] || '';
const post = path.basename(process.argv[1]) === 'post.js';
const tag = inp('tag'), order = path.join(e.RUNNER_TEMP, 'nu_order');
const big = 'zeile ü 日\n  x=1<<E\n' + 'é'.repeat(3000) + '\n';
if (!post) {
  console.log(`DIFF::${tag}.main=${inp('late')} n=${e.NENV || ''}`);
  fs.appendFileSync(e.GITHUB_OUTPUT, `n=nv-${tag}\n`);
  fs.appendFileSync(e.GITHUB_STATE, `m<<Q_Q\n${big}\nQ_Q\nk=sk-${tag}\n`);
  if (inp('fail') === 'main') process.exitCode = 1;
} else {
  fs.appendFileSync(order, tag + ',');
  console.log(`DIFF::${tag}.post=${inp('late')} st=${e.STATE_m === big} ${e.STATE_k} order=${fs.readFileSync(order, 'utf8')}`);
  if (inp('fail') === 'post') process.exitCode = 1;
}
