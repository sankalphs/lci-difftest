const http = require('http'), { WebSocketServer } = require('ws');
const srv = http.createServer((q, r) => {
  if (q.url === '/up') return r.end('up');
  if (q.url === '/events') { r.writeHead(200, { 'content-type': 'text/event-stream' }); let n = 0; const t = setInterval(() => { r.write(`id: ${n}\ndata: tick ${n++}\n\n`); if (n > 4 && !q.headers['last-event-id']) { clearInterval(t); r.end(); } }, 100); q.on('close', () => clearInterval(t)); return; }
  r.statusCode = 404; r.end();
});
const wss = new WebSocketServer({ server: srv, path: '/chat', maxPayload: 1024 });
wss.on('connection', (s) => { s.on('error', (e) => console.log('ERR', e.message)); s.on('message', (m) => { if (`${m}` === 'hang') return; for (const c of wss.clients) c.send(`${m}`.toUpperCase()); }); });
srv.listen(+process.env.PORT || 0, process.env.HOST, () => console.log('PORT=' + srv.address().port));
process.on('SIGTERM', () => { console.log('bye'); process.exit(0); });
