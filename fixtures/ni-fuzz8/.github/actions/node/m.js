const fs=require('fs'),p=process.env,ln=s=>s.replace(/\s+/g,'_');
console.log(`DIFF::${p.INPUT_K}.n=${ln(p.INPUT_X)}|${p.INPUT_M}|${p.GITHUB_ACTION}|${p.E1}|${p.E2}|${p.TRAIL}`);
fs.appendFileSync(p.GITHUB_OUTPUT,'o=n'+ln(p.INPUT_X)+'\n');fs.appendFileSync(p.GITHUB_STATE,'k='+p.INPUT_K+'\n');
fs.appendFileSync(p.GITHUB_ENV,`TRAIL=${p.TRAIL}n\n`);
if(p.INPUT_F==='1')process.exit(3);
