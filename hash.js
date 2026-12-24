// the call that setup-uv, setup-gradle and other actions make for their cache key
require('@actions/glob').hashFiles('**/uv.lock').then(h => {
  console.log('DIFF::hash=' + (h ? 'yes' : 'none'));
  if (!h) process.exit(1);
});
