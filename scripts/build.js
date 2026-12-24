const fs = require('fs');
fs.rmSync('dist', {recursive: true, force: true});
fs.mkdirSync('dist');
for (const f of fs.readdirSync('src')) fs.copyFileSync('src/' + f, 'dist/' + f);
fs.cpSync('node_modules/is-number', 'dist/node_modules/is-number', {recursive: true});
