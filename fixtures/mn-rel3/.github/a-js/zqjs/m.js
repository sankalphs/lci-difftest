const {spawnSync} = require('child_process'), fs = require('fs'), path = require('path');
const e = process.env, f = path.join(e.RUNNER_TEMP, 'zq' + process.pid + '.sh');
fs.writeFileSync(f, e.INPUT_ZQS);
const a = {'': ['bash', ['-e', f]], bash: ['bash', ['--noprofile', '--norc', '-eo', 'pipefail', f]], sh: ['sh', ['-e', f]]}[e.INPUT_ZQSH];
const env = {...e}; for (const k of ['INPUT_ZQS', 'INPUT_ZQSH', 'INPUT_ZQWD']) delete env[k];
const r = spawnSync(a[0], a[1], {stdio: ['ignore', 'inherit', 'inherit'], cwd: path.resolve(e.INPUT_ZQWD), env});
process.exitCode = r.status === null ? 1 : r.status;
