const fs = require('fs'), p = require('path');
const t = process.env.INPUT_TAG || 'x';
const ap = process.env.GITHUB_ACTION_PATH || '';
let ver = 'none';
try { ver = fs.readFileSync(p.join(__dirname, '..', 'VERSION'), 'utf8').trim(); } catch (e) {}
console.log(`DIFF::${t}.ver=${ver}`);
console.log(`DIFF::${t}.aref=${process.env.GITHUB_ACTION_REF}`);
console.log(`DIFF::${t}.arepo=${process.env.GITHUB_ACTION_REPOSITORY}`);
console.log(`DIFF::${t}.apath_tail=${p.basename(ap)}`);
console.log(`DIFF::${t}.dirname_tail=${p.basename(__dirname)}`);
