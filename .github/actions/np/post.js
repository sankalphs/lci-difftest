const fs = require('fs');
const os = process.env.RUNNER_OS;
const t = process.env.RUNNER_TEMP;
console.log(`DIFF::np_post_${os}=ran|${process.env.STATE_yzst || 'nostate'}|temp=${fs.existsSync(t) ? 'yes' : 'no'}`);
let w = 'ok';
try { fs.appendFileSync(process.env.GITHUB_OUTPUT, 'p=1\n'); } catch (e) { w = 'fail:' + e.code; }
console.log(`DIFF::np_post_write_${os}=${w}`);
