const fs=require('fs');const e=process.env;const t=e.INPUT_TAG;
fs.appendFileSync(e.GITHUB_STATE,`tag=${t}\ns=${t}-st\n`);
if(e.INPUT_OUT)fs.appendFileSync(e.GITHUB_OUTPUT,`o=${e.INPUT_OUT}\n`);
console.log(`DIFF::main_${t}=v:${e.INPUT_V}|E:${e.E}|GE:${e.GE}`);
if(e.INPUT_FAIL)process.exit(3);
