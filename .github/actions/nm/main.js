let v = 'none';
try { v = require('qgmod').v; } catch (e) { v = 'err:' + e.code; }
console.log('DIFF::nm.mod=' + v);
