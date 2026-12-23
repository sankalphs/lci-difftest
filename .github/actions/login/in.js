const fs = require('fs'), e = process.env;
fs.appendFileSync(e.GITHUB_ENV, `REGISTRY_USER=${e.INPUT_USER}\n`);
fs.appendFileSync(e.GITHUB_STATE, `user=${e.INPUT_USER}\n`);
