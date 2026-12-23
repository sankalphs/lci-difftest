const fs=require('fs');const v=require('./lib').v;
if(process.env.STATE_v){console.log(`DIFF::selfpost${process.env.STATE_v}=${v}`);}
else{fs.appendFileSync(process.env.GITHUB_OUTPUT,`o=n${v}\n`);fs.appendFileSync(process.env.GITHUB_STATE,`v=${v}\n`);}
