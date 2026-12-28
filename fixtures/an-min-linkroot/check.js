// as in many actions: refuse a file outside of the workspace
const path = require('path');
const rel = path.relative(process.env.GITHUB_WORKSPACE, path.resolve(process.argv[2]));
if (rel.startsWith('..')) { console.error(`${rel} is outside of the workspace`); process.exit(1); }
console.log('DIFF::rel=' + rel);
