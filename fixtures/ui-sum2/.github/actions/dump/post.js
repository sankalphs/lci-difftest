const fs = require('fs');
const path = require('path');
const f = path.join(process.env.RUNNER_TEMP, 'ui-paths-' + process.env.UI_JOB + '.txt');
let lines = [];
try { lines = fs.readFileSync(f, 'utf8').split(/\r?\n/).filter(Boolean); } catch (e) { console.log('no paths file'); }
for (const l of lines) {
  const i = l.indexOf('|');
  const n = l.slice(0, i), p = l.slice(i + 1);
  let raw = 'NONE', scr = 'NONE';
  try { raw = fs.readFileSync(p).subarray(0, 200).toString('hex'); } catch (e) {}
  try { scr = fs.readFileSync(p + '-scrubbed').subarray(0, 200).toString('hex'); } catch (e) {}
  console.log('DIFF::raw.' + n + '=' + raw);
  console.log('SCRUB::' + n + '=' + scr);
}
let n = 0;
for (const l of lines) {
  const dir = path.dirname(l.slice(l.indexOf('|') + 1));
  try { n = fs.readdirSync(dir).filter(x => x.endsWith('-scrubbed')).length; } catch (e) {}
  break;
}
console.log('SCRUBCOUNT::' + n);
