const fs = require('fs');
const path = require('path');
const e = process.env;
const t = e.INPUT_TAG;
const rel = (x) => path.relative(e.GITHUB_WORKSPACE, x).split(path.sep).join('/');
const u = (v) => (v === undefined ? 'unset' : v);
console.log(`DIFF::${t}_js_v=${u(e.INPUT_V)}`);
console.log(`DIFF::${t}_js_ap=${e.GITHUB_ACTION_PATH ? rel(e.GITHUB_ACTION_PATH) : 'unset'}`);
console.log(`DIFF::${t}_js_env=${u(e.WRAP_ENV)}|${u(e.OUTER_ENV)}`);
console.log(`DIFF::${t}_js_inputs=${Object.keys(e).filter((k) => k.toUpperCase().startsWith('INPUT_')).sort().join(',')}`);
fs.appendFileSync(e.GITHUB_OUTPUT, `o=js-${u(e.INPUT_V)}\n`);
fs.appendFileSync(e.GITHUB_STATE, `st=${t}\n`);
fs.appendFileSync(e.GITHUB_ENV, `JS_SET_${t}=yes\n`);
if (e.INPUT_FAIL === 'true') {
  console.log('::error::planted nested failure');
  process.exit(7);
}
