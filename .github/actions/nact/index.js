const fs = require('fs');
const m = process.env['INPUT_MODE'] || '';
if (process.env.GITHUB_OUTPUT) fs.appendFileSync(process.env.GITHUB_OUTPUT, `m=${m}\n`);
if (m === 'errexit0') {
  console.log('::error::only an error annotation');
} else if (m === 'exitcode') {
  console.log('::error::set failed');
  process.exitCode = 1;
} else if (m === 'throw') {
  throw new Error('boom');
} else if (m === 'exit2') {
  process.exit(2);
} else if (m === 'stderr') {
  console.error('to stderr only');
} else if (m === 'warn') {
  console.log('::warning::a warning');
}
