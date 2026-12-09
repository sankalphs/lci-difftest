// Prints, for each name: unset | dummy | other(len>0, trailing slash y/n) | empty. No values.
const names = ['ACTIONS_RUNTIME_URL', 'ACTIONS_CACHE_URL', 'ACTIONS_RESULTS_URL', 'ACTIONS_CACHE_SERVICE_V2',
  'ACTIONS_ID_TOKEN_REQUEST_URL', 'ACTIONS_RUNTIME_TOKEN'];
for (const n of names) {
  const v = process.env[n];
  let c;
  if (v === undefined) c = 'unset';
  else if (v === '') c = 'empty';
  else if (v.startsWith('ux-')) c = 'dummy';
  else c = 'other' + (v.endsWith('/') ? '-slash' : '');
  console.log(`DIFF::${process.env.UXP}_${n}=${c}`);
}
