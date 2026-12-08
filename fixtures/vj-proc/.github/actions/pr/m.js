const fs = require('fs'), path = require('path'), os = require('os'), cp = require('child_process');
const e = process.env;
const P = (k, v) => console.log('DIFF::' + e.GITHUB_ACTION + '.' + k.slice(2) + '=' + v);
P('m.GITHUB_ACTION', e.GITHUB_ACTION);
const sep = process.platform === 'win32' ? ';' : ':';
const norm = s => process.platform === 'win32' ? s.toLowerCase().replace(/[\\/]+$/, '') : s.replace(/\/+$/, '');
const execDir = norm(path.dirname(process.execPath));
P('m.path_has_execdir', (e.PATH || e.Path || '').split(sep).some(p => norm(p) === execDir));
P('m.platform', process.platform);
P('m.arch', process.arch);
P('m.release', process.release.name);
P('m.has_send', typeof process.send);
P('m.node_channel', e.NODE_CHANNEL_FD === undefined ? 'unset' : 'set');
P('m.wdenv', e.PWD === undefined ? 'none' : (norm(e.PWD) === norm(process.cwd()) ? 'same' : 'differs'));
P('m.tmpdir_is_runner_temp', norm(os.tmpdir()) === norm(e.RUNNER_TEMP || ''));
P('m.stdin_tty', String(process.stdin.isTTY));
let kind = 'err';
try {
  const st = fs.fstatSync(0);
  kind = st.isFIFO() ? 'fifo' : st.isCharacterDevice() ? 'chr' : st.isFile() ? 'file' : st.isSocket() ? 'socket' : 'other';
} catch (x) { kind = 'err:' + x.code; }
P('m.stdin_kind', kind);
const r = cp.spawnSync(process.execPath, ['-e', "let n=0;process.stdin.on('data',d=>n+=d.length);process.stdin.on('end',()=>{console.log('eof:'+n)});process.stdin.on('error',x=>console.log('error:'+x.code))"], { stdio: ['inherit', 'pipe', 'pipe'], timeout: 5000, encoding: 'utf8' });
P('m.stdin_read', r.error ? ('spawn:' + r.error.code) : (r.stdout.trim() || ('none:' + r.status)));
fs.appendFileSync(e.GITHUB_STATE, 'k=v\n');
