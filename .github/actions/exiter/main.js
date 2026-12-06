const fs = require('fs');
const m = process.env.INPUT_MODE;
console.log(`DIFF::${m}_start=1`);
fs.appendFileSync(process.env.GITHUB_OUTPUT, `before=${m}\n`);
fs.appendFileSync(process.env.GITHUB_STATE, `mode=${m}\n`);
switch (m) {
  case 'exitcode':
    process.exitCode = 3;
    break;
  case 'throw':
    throw new Error('planted throw');
  case 'exit2':
    process.exit(2);
    break;
  case 'errorcmd':
    console.log('::error::annotated but exit 0');
    break;
  case 'reject':
    Promise.reject(new Error('planted unhandled rejection'));
    break;
  case 'async':
    setTimeout(() => {
      console.log('DIFF::async_late=1');
      process.exitCode = 6;
    }, 300);
    break;
  case 'exit0late':
    process.exitCode = 9;
    process.exitCode = 0;
    break;
  case 'exit256':
    process.exit(256);
    break;
  case 'kill':
    process.kill(process.pid, 'SIGTERM');
    break;
  case 'syntax':
    eval('this is not js');
    break;
  default:
    break;
}
