const fs = require('fs')
for (const k of ['ACTIONS_RESULTS_URL', 'ACTIONS_RUNTIME_TOKEN', 'ACTIONS_CACHE_SERVICE_V2'])
  fs.appendFileSync(process.env.GITHUB_ENV, `${k}=${process.env[k] ?? ''}\n`)
