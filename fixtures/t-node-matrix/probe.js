// Prints version facts and feature support as DIFF markers.
const v = process.versions.node.split('.');
const out = (k, val) => console.log(`DIFF::${k}=${val}`);
out('node_major', v[0]);
out('out_major', (process.argv[2] || 'none').replace(/^v/, '').split('.')[0]);
out('lts', process.release.lts || 'none');
out('toSorted', typeof Array.prototype.toSorted === 'function');
out('getBuiltinModule', typeof process.getBuiltinModule === 'function');
out('withResolvers', typeof Promise.withResolvers === 'function');
out('RegExp_escape', typeof RegExp.escape === 'function');
let esm = 'fail';
try {
  esm = require('./lib/esm.mjs').answer === 42 ? 'ok' : 'wrong';
} catch (e) {
  esm = e.code || e.name;
}
out('require_esm', esm);
out('ms', require('ms')('2h'));
