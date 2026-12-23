const fs=require('fs');const f=process.env.RUNNER_TEMP+'/posts.txt';
fs.appendFileSync(f,process.env.INPUT_X+' ');console.log(`DIFF::post${process.env.INPUT_X}=${fs.readFileSync(f,'utf8').trim()}`);