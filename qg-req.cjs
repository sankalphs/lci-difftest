const p = require('path');
globalThis.QG_REQ = 'loaded';
console.log('DIFF::req.' + (process.env.QG_TAG || 'none') + '.' + p.basename(process.argv[1] || 'none').replace(/\W/g, '_') + '=1');
