const e = process.env;
const ks = Object.keys(e).filter((k) => k.startsWith('STATE_')).sort();
console.log('DIFF::post_state=' + ks.map((k) => JSON.stringify(k) + ':' + JSON.stringify(e[k])).join('|'));
