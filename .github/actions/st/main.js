const PH = 'main';

const e = process.env;
const tag = e.INPUT_TAG;
const safe = (k) => k.replace(/[^A-Za-z0-9_.-]/g, '.');
const keys = Object.keys(e).filter((k) => k.toUpperCase().startsWith('STATE_')).sort();
console.log(`DIFF::${PH}_${tag}_keys=${keys.map(safe).join(',')}`);
for (const k of keys) console.log(`DIFF::${PH}_${tag}_v_${safe(k)}=${JSON.stringify(e[k])}`);

require('fs').appendFileSync(e.GITHUB_STATE, `frommain=m-${tag}\ndup=main\nplain=main-${tag}\n`);
