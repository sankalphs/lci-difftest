const p = require('path');
const d = p.dirname(process.execPath);
const f = process.platform === 'win32' ? p.join(d, 'node_modules/npm/package.json') : p.join(d, '..', 'lib', 'node_modules/npm/package.json');
console.log(require(f).version);
