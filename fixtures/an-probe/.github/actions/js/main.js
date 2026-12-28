const fs = require('fs'), path = require('path'), os = require('os');
const e = process.env, ws = e.GITHUB_WORKSPACE;
const rel = path.relative(ws, __dirname);
fs.appendFileSync(e.GITHUB_OUTPUT, `seen=${e.INPUT_TEXT}|${rel}|${process.cwd() === ws}|${os.EOL === '\n'}\n`);
fs.appendFileSync(e.GITHUB_STATE, 'k=v\n');
const d = fs.mkdtempSync(path.join(os.tmpdir(), 'x-')); fs.rmdirSync(d);
console.log('DIFF::js_tty=' + [process.stdin.isTTY, process.stdout.isTTY].join());
console.log('DIFF::js_require=' + require(path.join(ws, 'sub/deep/m.js')).v);
