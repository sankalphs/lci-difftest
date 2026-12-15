const ks = Object.keys(process.env).filter(k => k.startsWith('INPUT_')).sort();
console.log('DIFF::ni_' + process.env.GITHUB_ACTION + '_envs=' + ks.map(k => k + '=' + process.env[k]).join(';'));
