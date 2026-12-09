const fs = require('fs');
const path = require('path');
const tag = process.env['INPUT_TAG'] || 'js';
const p = process.env.GITHUB_STEP_SUMMARY;
if ((process.env['INPUT_BIG'] || 'no') === 'yes') {
  fs.appendFileSync(p, 'z'.repeat(1100 * 1024));
  console.log('DIFF::' + tag + '.postbig.size=' + fs.statSync(p).size);
} else {
  fs.appendFileSync(p, tag + '-post\n');
  fs.appendFileSync(path.join(process.env.RUNNER_TEMP, 'ui-paths-' + process.env.UI_JOB + '.txt'), tag + 'post|' + p + '\n');
}
