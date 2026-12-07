const fs = require('fs'), path = require('path'), e = process.env;
const f = path.join(e.RUNNER_TEMP, 'zy-seq.txt');
fs.appendFileSync(f, 'main:' + e.INPUT_TAG + '\n');
console.log('DIFF::' + e.INPUT_TAG + '_main=' + fs.readFileSync(f, 'utf8').trim().split(/\r?\n/).join(','));
