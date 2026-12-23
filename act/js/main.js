const fs=require('fs'),e=process.env;
const s=(v)=>String(v).replace(e.GITHUB_WORKSPACE,'WS').replace(e.RUNNER_TEMP,'RT');
console.log('DIFF::js cwd='+s(process.cwd())+' p='+(e.INPUT_P===e.GITHUB_WORKSPACE?'same':'other')+' ap='+s(e.GITHUB_ACTION_PATH)+' temp='+fs.existsSync(e.RUNNER_TEMP)+' ev='+fs.existsSync(e.GITHUB_EVENT_PATH)+' home='+(e.HOME===process.env.HOME)+' pwd='+s(e.PWD)+' '+(e.OLDPWD===undefined));
fs.appendFileSync(e.GITHUB_OUTPUT,'o=1\n');fs.appendFileSync(e.GITHUB_ENV,'JSENV=x\n');fs.appendFileSync(e.GITHUB_STATE,'st=ok\n');fs.appendFileSync(e.GITHUB_PATH,'/js/bin\n');
