const fs = require('fs');
fs.appendFileSync(process.env.GITHUB_STATE, 'port=81\n');
fs.appendFileSync(process.env.GITHUB_OUTPUT, 'port=81\n');
fs.writeFileSync(process.env.RUNNER_TEMP + '/up', 'x');
process.on('SIGINT', () => { fs.appendFileSync(process.env.GITHUB_OUTPUT, 'bye=int\n'); process.exit(0); });
setInterval(() => {}, 1000);
