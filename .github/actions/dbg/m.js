const p=process.env;
require('fs').appendFileSync(p.GITHUB_OUTPUT,`o=${p.INPUT_VERBOSE}/${p.INPUT_RAW}/${p.RUNNER_DEBUG}\n`);
console.log('::debug::from js');
