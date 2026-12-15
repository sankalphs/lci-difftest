const fs = require('fs'), p = require('path');
fs.rmSync(p.join(__dirname, 'post.js'));
console.log('DIFF::dp.main=1');
