const e = process.env;
if (e.INPUT_CMD) console.log(e.INPUT_CMD);
// INPUT_TEXT holds the two characters backslash and n for each line end.
require('fs').appendFileSync(e.GITHUB_STATE, e.INPUT_TEXT.split('\\n').join('\n'));
