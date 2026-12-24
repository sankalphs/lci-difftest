// codegen: reads the schema outside of this package (no tool knows it as an input)
const fs = require('fs'), path = require('path');
const s = fs.readFileSync(path.join(__dirname, '../../schema/greet.proto'), 'utf8');
fs.mkdirSync(path.join(__dirname, 'dist'), {recursive: true});
fs.writeFileSync(path.join(__dirname, 'dist/index.js'), `module.exports = ${JSON.stringify({text: /default: (\w+)/.exec(s)[1]})};\n`);
