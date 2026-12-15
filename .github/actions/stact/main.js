const fs = require('fs');
fs.appendFileSync(process.env.GITHUB_STATE, 'qs=1\nQS=2\nQs2=a\n');
fs.appendFileSync(process.env.GITHUB_OUTPUT, 'qo=1\nQO=2\nQo2=b\n');
console.log('DIFF::st_main=ran');
