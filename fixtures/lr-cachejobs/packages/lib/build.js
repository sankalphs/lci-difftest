const fs = require('fs'), path = require('path');
const g = require('../gen/dist/index.js');
fs.mkdirSync(path.join(__dirname, 'dist'), {recursive: true});
fs.writeFileSync(path.join(__dirname, 'dist/index.js'), `exports.greet = n => ${JSON.stringify(g.text)} + ' ' + n;\n`);
