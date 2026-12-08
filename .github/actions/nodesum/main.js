const fs = require('fs');
const p = process.env.GITHUB_STEP_SUMMARY;
console.log('DIFF::main.size_at_start=' + fs.statSync(p).size);
fs.appendFileSync(p, 'main-content\n');
fs.appendFileSync(process.env.GITHUB_ENV, 'VA_MAINSUM=' + p + '\n');
fs.appendFileSync(process.env.GITHUB_STATE, 'sumpath=' + p + '\n');
