const fs=require('fs'),os=require('os');
const p=(k,v)=>console.log(`DIFF::node_${k}=${v}`);
p('cwd',process.cwd().slice(0,5)); p('home',process.env.HOME); p('ws',process.env.GITHUB_WORKSPACE.slice(0,5));
p('temp',process.env.RUNNER_TEMP); p('tc',process.env.RUNNER_TOOL_CACHE); p('input',process.env.INPUT_P.slice(0,5));
p('os',fs.readFileSync('/etc/os-release','utf8').match(/^ID=(.*)$/m)[1]); p('uid',process.getuid());
p('dirname',__dirname.slice(0,5)); p('results',!!process.env.ACTIONS_RESULTS_URL); p('runtime',!!process.env.ACTIONS_RUNTIME_TOKEN);
p('major',process.versions.node.split('.')[0]);
fs.appendFileSync(process.env.GITHUB_STATE,'s=1\n'); fs.appendFileSync(process.env.GITHUB_PATH,'/opt/x/bin\n');
