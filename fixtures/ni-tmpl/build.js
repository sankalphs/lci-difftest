const fs = require('fs');
const ms = fs.readFileSync(require.resolve('ms'), 'utf8');
fs.writeFileSync('dist/index.js', `const mod={};(function(module){${ms}})(mod);\nconst ms=mod.exports;\n` + fs.readFileSync('src/main.js', 'utf8'));
