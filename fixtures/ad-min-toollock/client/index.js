const http = require('http');
const cache = process.env.RUNNER_TOOL_CACHE; // each bundle of @actions/tool-cache reads it
let n = 0;
const get = () => http.get('http://127.0.0.1:38124/', r => r.on('data', d => console.log('DIFF::client=' + d)))
  .on('error', () => { if (++n < 40) setTimeout(get, 500); else { console.log('DIFF::client=no server'); process.exit(1); } });
get();
