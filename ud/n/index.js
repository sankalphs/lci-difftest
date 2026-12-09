const fs = require('fs'), p = require('path');
console.log('DIFF::' + process.env.INPUT_KEY + '=n-v2/' + fs.readFileSync(p.join(__dirname, 'ver.txt'), 'utf8').trim());
