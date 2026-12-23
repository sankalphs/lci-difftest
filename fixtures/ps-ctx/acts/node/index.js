const n = Object.keys(process.env).filter(k => /^(GITHUB|RUNNER|ACTIONS|CI$|Image)/.test(k)).sort();
console.log('DIFF::node.env=' + n.join(','));
console.log('DIFF::node.major=' + process.versions.node.split('.')[0]);
console.log('DIFF::node.cachemode=' + process.env.ACTIONS_CACHE_MODE);
