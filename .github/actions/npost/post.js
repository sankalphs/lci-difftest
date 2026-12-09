const tag = process.env['INPUT_TAG'] || 'x';
console.log(`DIFF::${tag}_post_js=${process.env['INPUT_JS'] || ''}`);
console.log(`DIFF::${tag}_post_env=${process.env['PJS'] || ''}`);
if ((process.env['INPUT_FAIL-POST'] || '') === '1') {
  console.log('::error::post failed on purpose');
  process.exitCode = 1;
}
