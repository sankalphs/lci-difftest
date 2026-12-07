const fs = require('fs');
const path = require('path');
const os = require('os');

const ws = process.env.GITHUB_WORKSPACE;
const own = fs.readFileSync(path.join(__dirname, 'n.txt'), 'utf8').trim();
const rel = fs.readFileSync(process.env.INPUT_FILE, 'utf8').trim();
const abs = fs.readFileSync(path.join(ws, process.env.INPUT_FILE), 'utf8').trim();
const cwdOk = fs.realpathSync(process.cwd()) === fs.realpathSync(ws);
console.log('DIFF::node_cwd=' + cwdOk);
console.log('DIFF::node_rel=' + rel + '/' + abs);
fs.appendFileSync(process.env.GITHUB_OUTPUT, 'got=' + own + '/' + rel + os.EOL);
fs.appendFileSync(process.env.GITHUB_ENV, 'YQ_NODE=' + path.join(ws, 'data') + os.EOL);
fs.appendFileSync(process.env.GITHUB_PATH, path.join(ws, 'tools', 'node') + os.EOL);
