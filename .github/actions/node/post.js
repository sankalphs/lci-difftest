const fs=require('fs');const f=process.env.RUNNER_TEMP+'/posts.txt';
fs.appendFileSync(f,process.env.STATE_k+' ');
console.log(`DIFF::post.${process.env.STATE_k}=x:${process.env.INPUT_X} order:${fs.readFileSync(f,'utf8').trim()} ga:${process.env.GITHUB_ACTION} acc:${process.env.ACC}`);
