const { spawnSync } = require('child_process'), fs = require('fs');
const t = process.env.STATE_p ? 'post' : 'main';
if (t === 'main') fs.appendFileSync(process.env.GITHUB_STATE, 'p=1\n');
console.log(`DIFF::node${t}.tty=${process.stdin.isTTY} ${process.stdout.isTTY} ${process.stdout.constructor.name} ${process.stdin.constructor.name}`);
let n = 0; process.stdin.on('data', d => { n += d.length; }).on('end', () => {
  console.log(`DIFF::node${t}.stdin=${n}`);
  spawnSync('bash', ['attrs.sh', 'node' + t], { stdio: 'inherit' });
  process.stdout.write('y'.repeat(300000) + '\n' + `DIFF::node${t}.after=yes\n`); process.exit(0);
});
