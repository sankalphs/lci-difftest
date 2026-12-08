const fs = require('fs');
const os = process.env.RUNNER_OS;
fs.appendFileSync(process.env.GITHUB_STATE, 'yzst=saved\n');
console.log(`DIFF::np_main_${os}=ran`);
