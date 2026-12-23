import fs from 'node:fs';
const s=new Set(); const w=fs.watch('src',{recursive:true},(e,f)=>s.add(f));
setTimeout(()=>{fs.mkdirSync('src/d/e',{recursive:true});},300);
setTimeout(()=>{fs.writeFileSync('src/d/e/x.txt','1');},900);
setTimeout(()=>{fs.rmSync('src/d',{recursive:true});w.close();console.log('DIFF::fswatch='+[...s].sort().join(','));},2000);
