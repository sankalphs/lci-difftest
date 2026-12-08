'use strict';
const keys = Object.keys(process.env).filter((k) => k.startsWith('R_')).sort();
for (const k of keys) {
  console.log('DIFF::r.' + k.slice(2) + '=' + JSON.stringify(process.env[k]));
}
for (const k of ['WI_NUM', 'WI_OBJ', 'WI_NL', 'WI_TRAILNL', 'WI_CR', 'WI_EMPTY', 'WI_NUL', 'WI_LATE']) {
  console.log('DIFF::env.' + k + '=' + JSON.stringify(process.env[k] === undefined ? 'unset' : process.env[k]));
}
const path = require('path');
const first = (process.env.PATH || '').split(path.delimiter)[0];
console.log('DIFF::env.path_first=' + JSON.stringify(path.basename(first)));
