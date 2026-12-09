const fs = require('fs');
// One counter file per job, so each call prints its own tag.
const f = require('path').join(process.env.RUNNER_TEMP, 'ucnode-count');
let n = 1;
try { n = Number(fs.readFileSync(f, 'utf8')) + 1; } catch (e) { /* first call */ }
fs.writeFileSync(f, String(n));
for (const name of ['ucj', 'ucn']) {
  const hits = Object.keys(process.env).filter((k) => k.toLowerCase() === name).sort();
  const parts = hits.map((k) => `${k}:${process.env[k]}`);
  console.log(`DIFF::nd${n}_${name}=${parts.join(',') || 'unset'}`);
}
