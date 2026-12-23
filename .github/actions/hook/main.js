require('fs').appendFileSync(process.env.GITHUB_STATE, `t=${process.env.INPUT_TAG}\n`);
