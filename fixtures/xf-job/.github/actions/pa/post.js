const fs = require('fs');
const path = require('path');
const tag = process.env.INPUT_TAG || 'notag';
const phase = process.argv[2] || require('path').basename(process.argv[1], '.js');
console.log(`DIFF::${phase}_${tag}=ran`);
if (phase === 'post') {
  const f = path.join(process.env.RUNNER_TEMP, `xf_posts_${process.env.GITHUB_JOB}`);
  fs.appendFileSync(f, tag + '\n');
}
