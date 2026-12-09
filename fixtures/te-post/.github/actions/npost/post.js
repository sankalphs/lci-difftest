console.log('post ran');
if ((process.env['INPUT_FAIL-POST'] || '') === '1') {
  console.log('::error::post failed on purpose');
  process.exitCode = 1;
}
