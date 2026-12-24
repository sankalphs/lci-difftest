const http = require('http');
const cache = process.env.RUNNER_TOOL_CACHE; // each bundle of @actions/tool-cache reads it
const s = http.createServer((q, r) => { r.end('up'); s.close(); });
s.listen(38124, '127.0.0.1');
setTimeout(() => process.exit(0), 60000);
