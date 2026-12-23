const http = require('http'), fs = require('fs'); let hits = 0; const todos = [];
http.createServer((q, r) => {
  if (q.url === '/api' && q.method === 'POST') { let b = ''; q.on('data', (d) => b += d).on('end', () => { todos.push(JSON.parse(b).t); r.end(JSON.stringify(todos)); }); return; }
  if (q.url === '/flaky') { r.statusCode = ++hits % 2 ? 503 : 200; return r.end('flaky ' + r.statusCode); }
  r.setHeader('content-type', 'text/html'); r.end(fs.readFileSync(__dirname + '/public/index.html'));
}).listen(+process.env.PORT || 3100, () => console.log('up'));
