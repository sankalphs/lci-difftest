const fs = require('fs');
const semver = require('semver');
if (!semver.valid(require('../package.json').version)) process.exit(3);
for (const f of fs.readdirSync('src')) if (/^var /m.test(fs.readFileSync('src/' + f, 'utf8'))) { console.error(f + ': no var'); process.exit(1); }
