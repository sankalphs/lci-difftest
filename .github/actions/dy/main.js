const fs = require('fs'), p = require('path');
fs.rmSync(p.join(__dirname, 'action.yml'));
console.log('DIFF::dy.main=1');
