const e = process.env;
const ks = Object.keys(e).filter((k) => k.startsWith('STATE_')).sort();
console.log('DIFF::' + e.INPUT_TAG + '_post=' + ks.map((k) => JSON.stringify(k) + ':' + JSON.stringify(e[k])).join('|'));
