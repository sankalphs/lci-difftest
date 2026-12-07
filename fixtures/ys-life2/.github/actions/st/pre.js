const PH = 'pre';

const e = process.env;
const tag = e.INPUT_TAG;
const safe = (k) => k.replace(/[^A-Za-z0-9_.-]/g, '.');
const keys = Object.keys(e).filter((k) => k.toUpperCase().startsWith('STATE_')).sort();
console.log(`DIFF::${PH}_${tag}_keys=${keys.map(safe).join(',')}`);
for (const k of keys) console.log(`DIFF::${PH}_${tag}_v_${safe(k)}=${JSON.stringify(e[k])}`);

const fs = require('fs');
fs.appendFileSync(e.GITHUB_STATE, [
  `plain=p-${tag}`, 'my-dash=d', 'Mixed.Case=m', 'eq=a=b', 'empty=', 'sp ace=s', 'trail=  v  ',
  'ml<<EOF_X', 'line1', '', 'line3', 'EOF_X', 'dup=first', 'dup=second', ''].join('\n'));
console.log(`::save-state name=cmdst::viacmd-${tag}`);
