const fs = require('fs');
const n = (fs.readFileSync('.git/config', 'utf8').match(/extraheader/gi) || []).length;
console.log('DIFF::main_xh=' + n);
