const ks = Object.keys(process.env)
  .filter((k) => k.toLowerCase() === 'qun')
  .sort()
  .map((k) => k + ':' + process.env[k]);
console.log(`DIFF::cn_node_${process.platform}=${ks.join(',')}`);
