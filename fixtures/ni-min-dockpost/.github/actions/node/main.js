const p=process.env, n=p.STATE_m?'post':'main';
if(!p.STATE_m) require('fs').appendFileSync(p.GITHUB_STATE,'m=1\n');
console.log(`DIFF::${n}=${p.INPUT_STATUS}|${p.INPUT_BUILT}|${p.INPUT_DFLT}|${p.S_ENV}`);
