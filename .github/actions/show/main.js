const cp = require('child_process');
const a = process.env.INPUT_ARGS;
console.log('DIFF::args=' + a.replace(/\n/g, '|').replace(/\/home\/runner\/work\/[^/]+\/[^/]+/g, '<host workspace>').replace(/\/__w\/[^/]+\/[^/]+/g, '<container workspace>'));
try {
  console.log('DIFF::ls=' + cp.execSync('ls ' + a.split('\n').pop().replace(/^--dir=?/, '')).toString().trim().replace(/\n/g, ' '));
} catch (e) { console.log('DIFF::ls=failed'); process.exitCode = 1; }
