// Adds one dir with GITHUB_PATH and persists the current PATH with GITHUB_ENV.
const fs = require('fs');
const path = require('path');
const d = path.join(process.env.RUNNER_TEMP, 'wpz');
fs.mkdirSync(d, { recursive: true });
fs.appendFileSync(process.env.GITHUB_PATH, d + '\n');
fs.appendFileSync(process.env.GITHUB_ENV, 'PATH=' + d + path.delimiter + process.env.PATH + '\n');
