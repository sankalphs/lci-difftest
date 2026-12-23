const fs = require('fs');
let n = 0;
for (const f of fs.readdirSync('src')) fs.readFileSync('src/' + f, 'utf8').split('\n').forEach((l, i) => {
  if (/\bdebugger\b/.test(l)) { n++; console.log(`::warning file=src/${f},line=${i + 1}::debugger statement`); }
});
fs.appendFileSync(process.env.GITHUB_OUTPUT, `hits=${n}\n`);
console.log('DIFF::lint.max=' + process.env.INPUT_MAX + ' node' + process.versions.node.split('.')[0]);
if (n > Number(process.env.INPUT_MAX)) { console.log(`::error::${n} hits`); process.exitCode = 1; }
