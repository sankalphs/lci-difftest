const fs = require('fs'); const e = process.env;
console.log('::set-output name=a::1');
fs.appendFileSync(e.GITHUB_OUTPUT, 'f=1\n');
fs.writeFileSync(e.GITHUB_OUTPUT, 'b=2\n', { flag: 'w' });
fs.appendFileSync(e.GITHUB_ENV, 'QG_E1=1\n');
fs.writeFileSync(e.GITHUB_ENV, 'QG_E2=2\n');
