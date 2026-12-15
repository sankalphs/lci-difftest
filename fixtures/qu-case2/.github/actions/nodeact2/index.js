const path = require('path');
const ap = process.env.GITHUB_ACTION_PATH || '';
const rel = (p) => path.relative(process.env.GITHUB_WORKSPACE || '', p).split(path.sep).join('/');
console.log(`DIFF::np_dirname=${rel(__dirname)}`);
console.log(`DIFF::np_filename=${path.basename(__filename)}`);
console.log(`DIFF::np_actpath=${rel(ap)}`);
console.log(`DIFF::np_actpath_raw_leaf=${ap.split(/[\\/]/).slice(-3).join('|')}`);
