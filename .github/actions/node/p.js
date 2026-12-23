const fs=require('fs'),p=process.env,ln=s=>s.replace(/\s+/g,'_'),f=p.RUNNER_TEMP+'/order.txt';
fs.appendFileSync(f,'x');
console.log(`DIFF::post.${p.STATE_k}=${fs.readFileSync(f,'utf8').length}|${ln(p.INPUT_X)}|${p.INPUT_M}|${p.INPUT_K}|${p.GITHUB_ACTION}|${p.E1}|${p.E2}|${p.TRAIL}`);
if(p.INPUT_PF==='1')process.exit(4);
