const fs=require('fs');const e=process.env;const t=e.STATE_tag;const f=e.RUNNER_TEMP+'/ord';
let n=0;try{n=+fs.readFileSync(f,'utf8')}catch{};n++;fs.writeFileSync(f,''+n);
console.log(`DIFF::post_${t}=n:${n}|v:${e.INPUT_V}|js:${e.INPUT_JS}|E:${e.E}|GE:${e.GE}|s:${e.STATE_s}|p:${e.PATH.split(':').slice(0,2).filter(x=>x.startsWith('/nq')).join(',')}|cwd:${process.cwd()===e.GITHUB_WORKSPACE}|A:${e.GITHUB_ACTION}|INPUT_TAG:${e.INPUT_TAG}`);
fs.appendFileSync(e.GITHUB_ENV,`GE=post-${t}\n`);
if(e.INPUT_PFAIL)process.exit(4);
