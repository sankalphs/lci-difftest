const p=process.env,ln=s=>s.replace(/\s+/g,'_');
console.log(`DIFF::${p.INPUT_K||'none'}.pre=${ln(p.INPUT_X)}|${p.INPUT_M}|${p.GITHUB_ACTION}|${p.E1}|${p.E2}|${p.TRAIL}`);
require('fs').appendFileSync(p.GITHUB_STATE,'k=P'+p.INPUT_K+'\n');
