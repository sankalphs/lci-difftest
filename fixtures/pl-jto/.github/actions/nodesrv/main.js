const fs=require('fs'),cp=require('child_process');
const ev=s=>fs.appendFileSync(process.env.RUNNER_TEMP+'/ev',s+'\n');
fs.appendFileSync(process.env.GITHUB_STATE,'st=1\n');
fs.appendFileSync(process.env.GITHUB_OUTPUT,'o=1\n');
cp.spawn(process.execPath,['web/child.js','3014'],{stdio:'inherit'});
process.on('SIGINT',()=>ev('int')); process.on('SIGTERM',()=>ev('term'));
setInterval(()=>{},1000);
