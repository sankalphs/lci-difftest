const fs = require('fs');
const tag = process.env['INPUT_TAG'] || 'x';
if (process.env.GITHUB_OUTPUT) fs.appendFileSync(process.env.GITHUB_OUTPUT, 'm=main\n');
console.log(`DIFF::${tag}_main_js=${process.env['INPUT_JS'] || ''}`);
