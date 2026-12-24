
const fs=require('fs');const e=process.env;
const p=(k,o)=>fs.appendFileSync(1,'DIFF::'+k+'='+JSON.stringify(o)+'\n');
const pick=(pre)=>Object.fromEntries(Object.entries(e).filter(([k])=>k.startsWith(pre)).sort().map(([k,v])=>[k.slice(pre.length),v]));
const T=e.INPUT_TAG+(e.STATE_x?'post':'');
p(T+'_in',pick('INPUT_'));p(T+'_e',pick('F_'));
p(T+'_g',Object.fromEntries(['GITHUB_WORKSPACE','RUNNER_TEMP','RUNNER_TOOL_CACHE','RUNNER_WORKSPACE','GITHUB_EVENT_PATH','GITHUB_ACTION_PATH','HOME'].map(k=>[k,e[k]])));
p(T+'_cwd',process.cwd());p(T+'_argv',process.argv.slice(1));
if(!e.STATE_x){fs.appendFileSync(e.GITHUB_OUTPUT,'p='+e.GITHUB_WORKSPACE+'/js\ni='+e.INPUT_PLAIN+'\n');fs.appendFileSync(e.GITHUB_STATE,'x='+e.GITHUB_WORKSPACE+'\n');}
else p(T+'_state',e.STATE_x);
