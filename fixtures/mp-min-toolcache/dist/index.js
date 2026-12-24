const fs = require('fs'), path = require('path'), {execSync} = require('child_process')
const dir = path.join(process.env.RUNNER_TOOL_CACHE, 'mp-mytool', '1.0.0', 'x64')
if (!fs.existsSync(dir + '.complete')) {
  console.log('DIFF::install=ran')
  fs.mkdirSync(dir, {recursive: true})
  fs.writeFileSync(dir + '/mytool', '#!/bin/sh\necho mytool 1.0\n', {mode: 0o755})
  fs.writeFileSync(dir + '.complete', '')
}
fs.appendFileSync(process.env.GITHUB_PATH, dir + '\n')
