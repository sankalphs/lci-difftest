// postinstall of a dependency: records what it saw and writes outside node_modules.
const fs = require('fs'), path = require('path');
const flag = process.env.VZ_FLAG || 'none';
const genv = process.env.VZ_GENV || 'none';
fs.writeFileSync(path.join(__dirname, 'flag.txt'), flag + ' ' + genv);
const init = process.env.INIT_CWD;
if (init) fs.writeFileSync(path.join(init, 'vz-generated.txt'), 'gen-' + flag);
const t = process.env.RUNNER_TEMP;
if (t) fs.writeFileSync(path.join(t, 'vz-post.txt'), 'tmp-' + flag);
let src = 'nofile';
try { src = fs.readFileSync(path.join(init || '.', 'vz-input.txt'), 'utf8').trim(); } catch (e) {}
fs.writeFileSync(path.join(__dirname, 'input.txt'), src);
console.log('vz-hook postinstall ran flag=' + flag);
