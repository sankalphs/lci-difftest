const ks = Object.keys(process.env)
  .filter((k) => /^state_qs/i.test(k))
  .sort()
  .map((k) => k + ':' + process.env[k]);
console.log(`DIFF::st_post_${process.platform}=${ks.join(',')}`);
