const e = process.env;
if (e.INPUT_CMD) console.log(e.INPUT_CMD);
require('fs').appendFileSync(e.GITHUB_STATE, e.INPUT_TEXT.replace(/\n/g, '\n'));
