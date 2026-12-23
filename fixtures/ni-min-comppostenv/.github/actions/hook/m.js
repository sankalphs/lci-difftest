const p=process.env, s=p.STATE_m?'post':'main';
if(!p.STATE_m) require('fs').appendFileSync(p.GITHUB_STATE,'m=1\n');
console.log(`DIFF::${s}-${p.OWN?'in-composite':'direct'}=${p.JOB_STATUS}|${p.IMAGE}|${p.INPUT_STATUS}|${p.OWN}`);
