const fs = require('fs');
for (const f of fs.readdirSync('lib')) fs.readFileSync('lib/' + f, 'utf8').split('\n').forEach((l, i) => { if (/\t/.test(l)) { console.log(`lib/${f}:${i + 1}: tab`); process.exitCode = 1; } });
