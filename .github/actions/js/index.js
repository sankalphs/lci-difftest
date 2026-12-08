const fs = require('fs');
const path = require('path');
const phase = process.env.STATE_phase === 'pre' ? 'main' : (process.env.STATE_phase === 'main' ? 'post' : 'pre');
const tag = (process.env.INPUT_TAG || 'js') + '.' + phase;
const ws = process.env.GITHUB_WORKSPACE;
const rel = path.relative(ws, process.cwd()).split(path.sep).join('/') || '.';
console.log(`DIFF::${tag}.cwd=${rel}`);
const sum = process.env.GITHUB_STEP_SUMMARY || '';
console.log(`DIFF::${tag}.sumset=${sum ? 1 : 0}`);
if (sum) {
  console.log(`DIFF::${tag}.sumsize0=${fs.existsSync(sum) ? fs.statSync(sum).size : 'missing'}`);
  fs.appendFileSync(sum, `${phase}\n`);
}
const prev = process.env['STATE_sum'];
if (prev) {
  console.log(`DIFF::${tag}.prevsame=${prev === sum ? 1 : 0}`);
  console.log(`DIFF::${tag}.prev=${fs.existsSync(prev) ? JSON.stringify(fs.readFileSync(prev, 'utf8')) : 'missing'}`);
}
fs.appendFileSync(process.env.GITHUB_STATE, `phase=${phase}\nsum=${sum}\n`);
