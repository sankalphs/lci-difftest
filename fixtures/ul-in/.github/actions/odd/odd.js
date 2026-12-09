const ks = Object.keys(process.env).filter((k) => k.toUpperCase().startsWith('INPUT_')).sort();
for (const k of ks) console.log('DIFF::' + process.env.UL_CASE + '.' + Buffer.from(k).toString('hex') + '=' + JSON.stringify(process.env[k]));
console.log('DIFF::' + process.env.UL_CASE + '.count=' + ks.length);
