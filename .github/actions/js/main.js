const fs = require('fs');
const path = require('path');
const tag = process.env['INPUT_TAG'] || 'js';
const p = process.env.GITHUB_STEP_SUMMARY;
fs.appendFileSync(p, tag + '-main\n');
fs.appendFileSync(path.join(process.env.RUNNER_TEMP, 'ui-paths-' + process.env.UI_JOB + '.txt'), tag + 'main|' + p + '\n');
