const fs = require('fs');
if (process.env.GITHUB_OUTPUT) fs.appendFileSync(process.env.GITHUB_OUTPUT, 'm=main\n');
console.log('main ran');
