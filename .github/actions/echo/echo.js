for (const n of ['A', 'D']) {
  const v = process.env['INPUT_' + n];
  console.log('DIFF::' + process.env.UL_CASE + '.' + n + '=' + (v === undefined ? 'unset' : JSON.stringify(v)));
}
