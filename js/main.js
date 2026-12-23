const fs = require('fs');
fs.appendFileSync(process.env.GITHUB_STATE, 'who=js\n');
fs.appendFileSync(process.env.GITHUB_OUTPUT, 'v=js\n');
fs.writeFileSync(process.env.RUNNER_TEMP + '/js-up', 'x');
setTimeout(() => {}, 1000 * Number(process.env.INPUT_SECS));
