const t = process.env.INPUT_TAG;
for (const k of ['OPT', 'REQ']) {
  const v = process.env['INPUT_' + k];
  console.log('DIFF::' + t + '_' + k.toLowerCase() + '=' + (v === undefined ? 'unset' : '[' + v + ']'));
}
