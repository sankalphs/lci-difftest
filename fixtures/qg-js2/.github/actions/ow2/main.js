const fs = require('fs'); const e = process.env;
console.log('::save-state name=s1::v1');
fs.appendFileSync(e.GITHUB_STATE, 's2=v2\n');
fs.writeFileSync(e.GITHUB_STATE, 's3=v3\n');
