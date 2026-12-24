const cache = require('@actions/cache');
const fs = require('fs');
(async () => {
  const key = 'le-' + process.env.GITHUB_RUN_ID;
  const id = await cache.saveCache(['data'], key);
  fs.rmSync('data', { recursive: true });
  const hit = await cache.restoreCache(['data'], key);
  console.log('DIFF::saved=' + (id > 0));
  console.log('DIFF::hit=' + (hit === key));
  if (hit !== key) process.exit(1);
})();
