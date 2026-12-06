const path = require('path');
const e = process.env;
const ap = e.GITHUB_ACTION_PATH;
console.log(`DIFF::${e.INPUT_TAG || 'direct'}_ap=${ap ? path.relative(e.GITHUB_WORKSPACE, ap).split(path.sep).join('/') : 'unset'}`);
